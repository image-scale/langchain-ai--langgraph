"""In-memory checkpoint saver implementation."""

from __future__ import annotations

import threading
from collections import defaultdict
from collections.abc import Iterator, Sequence
from contextlib import asynccontextmanager, contextmanager
from typing import Any, Optional

from langchain_core.runnables import RunnableConfig

from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
)
from langgraph.checkpoint.serde.base import SerializerProtocol


class PersistentDict(dict):
    """A dict that can be used as a persistent store."""

    pass


class InMemorySaver(BaseCheckpointSaver):
    """In-memory checkpoint saver.

    Stores checkpoints in memory using a dict-like storage backend.
    """

    def __init__(
        self,
        *,
        serde: Optional[SerializerProtocol] = None,
    ) -> None:
        super().__init__(serde=serde)
        self.storage: dict[str, dict[str, tuple[bytes, bytes, Optional[str]]]] = (
            defaultdict(dict)
        )
        self.writes: dict[str, dict[str, dict[str, list[tuple[str, bytes]]]]] = (
            defaultdict(lambda: defaultdict(dict))
        )
        self.lock = threading.Lock()

    @contextmanager
    def __enter__(self) -> "InMemorySaver":
        yield self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        pass

    @asynccontextmanager
    async def __aenter__(self) -> "InMemorySaver":
        yield self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        pass

    def _get_thread_key(self, config: RunnableConfig) -> str:
        """Get the storage key for a thread."""
        configurable = config.get("configurable", {})
        thread_id = configurable.get("thread_id", "")
        checkpoint_ns = configurable.get("checkpoint_ns", "")
        return f"{thread_id}:{checkpoint_ns}"

    def _get_checkpoint_key(self, config: RunnableConfig) -> Optional[str]:
        """Get the checkpoint key from config."""
        configurable = config.get("configurable", {})
        return configurable.get("checkpoint_id")

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        """Get a checkpoint tuple by config."""
        thread_key = self._get_thread_key(config)
        checkpoint_id = self._get_checkpoint_key(config)

        with self.lock:
            thread_storage = self.storage.get(thread_key, {})

            if checkpoint_id:
                # Get specific checkpoint
                if checkpoint_id in thread_storage:
                    return self._load_checkpoint(config, thread_key, checkpoint_id)
            else:
                # Get latest checkpoint
                if thread_storage:
                    latest_id = max(thread_storage.keys())
                    return self._load_checkpoint(config, thread_key, latest_id)

        return None

    def _load_checkpoint(
        self, config: RunnableConfig, thread_key: str, checkpoint_id: str
    ) -> Optional[CheckpointTuple]:
        """Load a checkpoint from storage."""
        checkpoint_data, metadata_data, parent_id = self.storage[thread_key][
            checkpoint_id
        ]

        checkpoint = self.serde.loads_typed(("msgpack", checkpoint_data))
        metadata = self.serde.loads_typed(("msgpack", metadata_data))

        # Combine with config metadata
        config_metadata = config.get("metadata", {})
        combined_metadata = {**metadata, **config_metadata}

        configurable = config.get("configurable", {})
        new_config: RunnableConfig = {
            "configurable": {
                "thread_id": configurable.get("thread_id", ""),
                "checkpoint_ns": configurable.get("checkpoint_ns", ""),
                "checkpoint_id": checkpoint_id,
            }
        }

        parent_config = None
        if parent_id:
            parent_config = {
                "configurable": {
                    "thread_id": configurable.get("thread_id", ""),
                    "checkpoint_ns": configurable.get("checkpoint_ns", ""),
                    "checkpoint_id": parent_id,
                }
            }

        # Get pending writes
        pending_writes = None
        writes_key = f"{thread_key}:{checkpoint_id}"
        if writes_key in self.writes:
            pending_writes = []
            for task_id, task_writes in self.writes[writes_key].items():
                for channel, writes_list in task_writes.items():
                    for write_data in writes_list:
                        task_path, value_data = write_data
                        value = self.serde.loads_typed(("msgpack", value_data))
                        pending_writes.append((task_id, channel, value))

        return CheckpointTuple(
            config=new_config,
            checkpoint=checkpoint,
            metadata=combined_metadata,
            parent_config=parent_config,
            pending_writes=pending_writes,
        )

    def list(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        """List checkpoints matching the given criteria."""
        results = []

        with self.lock:
            if config is None:
                # List all checkpoints
                for thread_key, thread_storage in self.storage.items():
                    thread_id, checkpoint_ns = thread_key.rsplit(":", 1)
                    for checkpoint_id in sorted(thread_storage.keys(), reverse=True):
                        cfg: RunnableConfig = {
                            "configurable": {
                                "thread_id": thread_id,
                                "checkpoint_ns": checkpoint_ns,
                                "checkpoint_id": checkpoint_id,
                            }
                        }
                        checkpoint_tuple = self._load_checkpoint(
                            cfg, thread_key, checkpoint_id
                        )
                        if checkpoint_tuple and self._matches_filter(
                            checkpoint_tuple.metadata, filter
                        ):
                            results.append(checkpoint_tuple)
            else:
                configurable = config.get("configurable", {})
                thread_id = configurable.get("thread_id", "")

                # Check if we should list across namespaces
                if "checkpoint_ns" in configurable:
                    thread_key = self._get_thread_key(config)
                    thread_storage = self.storage.get(thread_key, {})

                    for checkpoint_id in sorted(thread_storage.keys(), reverse=True):
                        cfg: RunnableConfig = {
                            "configurable": {
                                "thread_id": thread_id,
                                "checkpoint_ns": configurable.get("checkpoint_ns", ""),
                                "checkpoint_id": checkpoint_id,
                            }
                        }
                        checkpoint_tuple = self._load_checkpoint(
                            cfg, thread_key, checkpoint_id
                        )
                        if checkpoint_tuple and self._matches_filter(
                            checkpoint_tuple.metadata, filter
                        ):
                            results.append(checkpoint_tuple)
                else:
                    # List across all namespaces for this thread
                    for thread_key, thread_storage in self.storage.items():
                        if thread_key.startswith(f"{thread_id}:"):
                            _, checkpoint_ns = thread_key.rsplit(":", 1)
                            for checkpoint_id in sorted(
                                thread_storage.keys(), reverse=True
                            ):
                                cfg: RunnableConfig = {
                                    "configurable": {
                                        "thread_id": thread_id,
                                        "checkpoint_ns": checkpoint_ns,
                                        "checkpoint_id": checkpoint_id,
                                    }
                                }
                                checkpoint_tuple = self._load_checkpoint(
                                    cfg, thread_key, checkpoint_id
                                )
                                if checkpoint_tuple and self._matches_filter(
                                    checkpoint_tuple.metadata, filter
                                ):
                                    results.append(checkpoint_tuple)

        # Apply before filter
        if before:
            before_id = before.get("configurable", {}).get("checkpoint_id")
            if before_id:
                results = [r for r in results if r.checkpoint["id"] < before_id]

        # Sort by checkpoint id descending
        results.sort(key=lambda x: x.checkpoint["id"], reverse=True)

        # Apply limit
        if limit:
            results = results[:limit]

        yield from results

    def _matches_filter(
        self, metadata: CheckpointMetadata, filter: Optional[dict[str, Any]]
    ) -> bool:
        """Check if metadata matches the filter."""
        if not filter:
            return True

        for key, value in filter.items():
            if metadata.get(key) != value:
                return False
        return True

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        """Store a checkpoint."""
        thread_key = self._get_thread_key(config)
        checkpoint_id = checkpoint["id"]

        # Get parent checkpoint id
        parent_id = self._get_checkpoint_key(config)

        # Serialize checkpoint and metadata
        checkpoint_data = self.serde.dumps_typed(checkpoint)[1]
        metadata_data = self.serde.dumps_typed(metadata)[1]

        with self.lock:
            self.storage[thread_key][checkpoint_id] = (
                checkpoint_data,
                metadata_data,
                parent_id,
            )

        configurable = config.get("configurable", {})
        return {
            "configurable": {
                "thread_id": configurable.get("thread_id", ""),
                "checkpoint_ns": configurable.get("checkpoint_ns", ""),
                "checkpoint_id": checkpoint_id,
            }
        }

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        """Store intermediate writes for a pending checkpoint."""
        thread_key = self._get_thread_key(config)
        checkpoint_id = self._get_checkpoint_key(config)

        if not checkpoint_id:
            return

        writes_key = f"{thread_key}:{checkpoint_id}"

        with self.lock:
            if task_id not in self.writes[writes_key]:
                self.writes[writes_key][task_id] = defaultdict(list)

            for channel, value in writes:
                value_data = self.serde.dumps_typed(value)[1]
                self.writes[writes_key][task_id][channel].append((task_path, value_data))
