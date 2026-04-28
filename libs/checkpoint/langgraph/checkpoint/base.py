"""Base classes and types for checkpoint storage."""

from __future__ import annotations

import abc
import asyncio
import copy
from collections.abc import AsyncIterator, Iterator, Sequence
from contextlib import asynccontextmanager, contextmanager
from typing import (
    Any,
    Dict,
    Literal,
    Optional,
    TypedDict,
    TypeVar,
    Union,
    get_type_hints,
)

# Define RunnableConfig locally to avoid langchain_core dependency
RunnableConfig = Dict[str, Any]

# Import SerializerProtocol for re-export
from langgraph.checkpoint.serde.base import SerializerProtocol

# Sentinel for metadata keys that shouldn't be passed through
EXCLUDED_METADATA_KEYS = frozenset(
    ["run_id", "langgraph_node", "langgraph_triggers", "langgraph_checkpoint_ns"]
)


class Checkpoint(TypedDict, total=False):
    """State checkpoint."""

    v: int
    id: str
    ts: str
    channel_values: dict[str, Any]
    channel_versions: dict[str, int]
    versions_seen: dict[str, dict[str, int]]
    pending_sends: list[tuple[str, Any]]


class CheckpointMetadata(TypedDict, total=False):
    """Metadata associated with a checkpoint."""

    source: Literal["input", "loop", "update", "fork"]
    step: int
    writes: dict[str, Any]
    parents: dict[str, str]
    score: Optional[int]
    run_id: str


ChannelVersions = dict[str, int]


class CheckpointTuple:
    """A tuple containing checkpoint data."""

    __slots__ = ("config", "checkpoint", "metadata", "parent_config", "pending_writes")

    def __init__(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        parent_config: Optional[RunnableConfig] = None,
        pending_writes: Optional[list[tuple[str, str, Any]]] = None,
    ) -> None:
        self.config = config
        self.checkpoint = checkpoint
        self.metadata = metadata
        self.parent_config = parent_config
        self.pending_writes = pending_writes

    def __iter__(self):
        yield self.config
        yield self.checkpoint
        yield self.metadata
        yield self.parent_config
        yield self.pending_writes

    def __getitem__(self, index):
        return tuple(self)[index]

    def __eq__(self, other):
        if isinstance(other, CheckpointTuple):
            return (
                self.config == other.config
                and self.checkpoint == other.checkpoint
                and self.metadata == other.metadata
                and self.parent_config == other.parent_config
                and self.pending_writes == other.pending_writes
            )
        return False


def empty_checkpoint() -> Checkpoint:
    """Create an empty checkpoint."""
    import uuid
    from datetime import datetime, timezone

    return Checkpoint(
        v=1,
        id=str(uuid.uuid4()),
        ts=datetime.now(timezone.utc).isoformat(),
        channel_values={},
        channel_versions={},
        versions_seen={},
        pending_sends=[],
    )


def copy_checkpoint(checkpoint: Checkpoint) -> Checkpoint:
    """Copy a checkpoint."""
    return Checkpoint(
        v=checkpoint["v"],
        id=checkpoint["id"],
        ts=checkpoint["ts"],
        channel_values=checkpoint.get("channel_values", {}).copy(),
        channel_versions=checkpoint.get("channel_versions", {}).copy(),
        versions_seen={
            k: v.copy() for k, v in checkpoint.get("versions_seen", {}).items()
        },
        pending_sends=checkpoint.get("pending_sends", []).copy(),
    )


def create_checkpoint(
    checkpoint: Checkpoint,
    channels: Optional[dict[str, Any]] = None,
    step: int = -1,
    *,
    id: Optional[str] = None,
) -> Checkpoint:
    """Create a new checkpoint based on an existing one."""
    import uuid
    from datetime import datetime, timezone

    new_versions = checkpoint.get("channel_versions", {}).copy()
    ts = datetime.now(timezone.utc).isoformat()

    return Checkpoint(
        v=1,
        id=id or str(uuid.uuid4()),
        ts=ts,
        channel_values=channels if channels is not None else {},
        channel_versions=new_versions,
        versions_seen=copy.deepcopy(checkpoint.get("versions_seen", {})),
        pending_sends=[],
    )


V = TypeVar("V", covariant=True)


def _with_msgpack_allowlist(saver: "BaseCheckpointSaver", allowlist: Sequence[tuple[str, str]]) -> "BaseCheckpointSaver":
    """Create a checkpoint saver with an allowlist for msgpack deserialization."""
    from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

    if not allowlist:
        return saver
    if not hasattr(saver, "serde") or saver.serde is None:
        return saver
    if not isinstance(saver.serde, JsonPlusSerializer):
        return saver

    # Create a new serde with the allowlist
    new_serde = saver.serde.with_msgpack_allowlist(allowlist)
    if new_serde is saver.serde:
        return saver

    # Create a proxy saver with the new serde
    return _AllowlistProxySaver(saver, new_serde)


class _AllowlistProxySaver:
    """Proxy saver that uses a different serializer."""

    def __init__(self, saver: "BaseCheckpointSaver", serde: "SerializerProtocol") -> None:
        self._saver = saver
        self.serde = serde

    def __getattr__(self, name: str) -> Any:
        return getattr(self._saver, name)

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        return self._saver.get_tuple(config)

    async def aget_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        return await self._saver.aget_tuple(config)

    def list(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        return self._saver.list(config, filter=filter, before=before, limit=limit)

    async def alist(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[CheckpointTuple]:
        async for item in self._saver.alist(config, filter=filter, before=before, limit=limit):
            yield item

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        return self._saver.put(config, checkpoint, metadata, new_versions)

    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        return await self._saver.aput(config, checkpoint, metadata, new_versions)

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        return self._saver.put_writes(config, writes, task_id, task_path)

    async def aput_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        return await self._saver.aput_writes(config, writes, task_id, task_path)


class BaseCheckpointSaver(abc.ABC):
    """Base class for checkpoint savers."""

    serde: "SerializerProtocol"

    def __init__(
        self,
        *,
        serde: Optional["SerializerProtocol"] = None,
    ) -> None:
        from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

        self.serde = serde if serde is not None else JsonPlusSerializer()

    def with_allowlist(
        self, allowlist: Sequence[tuple[str, str]]
    ) -> "BaseCheckpointSaver":
        """Create a proxy saver with msgpack allowlist."""
        return _with_msgpack_allowlist(self, allowlist)

    @contextmanager
    def __enter__(self) -> "BaseCheckpointSaver":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        pass

    @asynccontextmanager
    async def __aenter__(self) -> "BaseCheckpointSaver":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        pass

    def get(self, config: RunnableConfig) -> Optional[Checkpoint]:
        """Get a checkpoint by config."""
        if value := self.get_tuple(config):
            return value.checkpoint
        return None

    async def aget(self, config: RunnableConfig) -> Optional[Checkpoint]:
        """Get a checkpoint by config (async)."""
        if value := await self.aget_tuple(config):
            return value.checkpoint
        return None

    @abc.abstractmethod
    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        """Get a checkpoint tuple by config."""
        ...

    async def aget_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        """Get a checkpoint tuple by config (async)."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.get_tuple, config
        )

    @abc.abstractmethod
    def list(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        """List checkpoints matching the given criteria."""
        ...

    async def alist(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[CheckpointTuple]:
        """List checkpoints matching the given criteria (async)."""
        for item in self.list(config, filter=filter, before=before, limit=limit):
            yield item

    @abc.abstractmethod
    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        """Store a checkpoint."""
        ...

    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        """Store a checkpoint (async)."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.put, config, checkpoint, metadata, new_versions
        )

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        """Store intermediate writes for a pending checkpoint."""
        pass

    async def aput_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        """Store intermediate writes for a pending checkpoint (async)."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.put_writes, config, writes, task_id, task_path
        )
