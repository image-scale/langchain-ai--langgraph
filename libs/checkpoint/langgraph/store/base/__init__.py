"""Base classes and types for store operations."""

from __future__ import annotations

import abc
import asyncio
import dataclasses
import json
import re
from collections.abc import AsyncIterator, Iterable, Iterator, Sequence
from datetime import datetime
from typing import Any, Literal, NamedTuple, Optional, Protocol, Tuple, TypedDict, Union

# Namespace validation
RESERVED_NAMESPACES = frozenset(["langgraph"])
INVALID_CHARS_PATTERN = re.compile(r"[.\s]")


class InvalidNamespaceError(ValueError):
    """Raised when a namespace is invalid."""

    pass


def _validate_namespace(namespace: Tuple[str, ...], *, allow_reserved: bool = False) -> None:
    """Validate a namespace tuple."""
    if not namespace:
        raise InvalidNamespaceError("Namespace cannot be empty")

    for part in namespace:
        if not part:
            raise InvalidNamespaceError("Namespace parts cannot be empty strings")
        if INVALID_CHARS_PATTERN.search(part):
            raise InvalidNamespaceError(
                f"Namespace part '{part}' contains invalid characters (periods or whitespace)"
            )

    if not allow_reserved and namespace[0] in RESERVED_NAMESPACES:
        raise InvalidNamespaceError(
            f"Namespace starting with '{namespace[0]}' is reserved"
        )


@dataclasses.dataclass
class Item:
    """A stored item."""

    value: dict[str, Any]
    key: str
    namespace: Tuple[str, ...]
    created_at: datetime
    updated_at: datetime
    score: Optional[float] = None

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Item):
            return False
        return (
            self.value == other.value
            and self.key == other.key
            and self.namespace == other.namespace
            and self.created_at == other.created_at
            and self.updated_at == other.updated_at
        )


@dataclasses.dataclass
class GetOp:
    """Operation to get an item."""

    namespace: Tuple[str, ...]
    key: str
    refresh_ttl: bool = True

    def __hash__(self) -> int:
        return hash((self.namespace, self.key, self.refresh_ttl))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, GetOp):
            return False
        return (
            self.namespace == other.namespace
            and self.key == other.key
            and self.refresh_ttl == other.refresh_ttl
        )


@dataclasses.dataclass
class PutOp:
    """Operation to put an item."""

    namespace: Tuple[str, ...]
    key: str
    value: Optional[dict[str, Any]]
    index: Union[bool, list[str]] = True

    def __hash__(self) -> int:
        return hash((self.namespace, self.key))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, PutOp):
            return False
        return (
            self.namespace == other.namespace
            and self.key == other.key
            and self.value == other.value
        )


@dataclasses.dataclass
class SearchOp:
    """Operation to search items."""

    namespace_prefix: Tuple[str, ...]
    filter: Optional[dict[str, Any]] = None
    limit: int = 10
    offset: int = 0
    query: Optional[str] = None

    def __hash__(self) -> int:
        filter_key = tuple(sorted(self.filter.items())) if self.filter else None
        return hash((self.namespace_prefix, filter_key, self.limit, self.offset, self.query))


@dataclasses.dataclass
class ListNamespacesOp:
    """Operation to list namespaces."""

    prefix: Optional[Tuple[str, ...]] = None
    suffix: Optional[Tuple[str, ...]] = None
    max_depth: Optional[int] = None
    limit: int = 100
    offset: int = 0


@dataclasses.dataclass
class MatchCondition:
    """Condition for matching items."""

    match_type: Literal["prefix", "suffix"]
    path: Tuple[str, ...]


class TTLConfig(TypedDict, total=False):
    """Configuration for TTL."""

    default_ttl: Optional[int]
    refresh_on_read: bool


Op = Union[GetOp, PutOp, SearchOp, ListNamespacesOp]
Result = Union[Item, list[Item], list[Tuple[str, ...]], None]


def get_text_at_path(data: Any, path: str) -> list[str]:
    """Extract text values at a JSONPath-like path.

    Supports:
    - Simple paths: "name", "info.age"
    - Array indexing: "items[0]", "items[-1]", "items[*]"
    - Wildcards: "info.*", "{name,age}"
    - Root: "$"
    """
    if data is None or (isinstance(data, dict) and not data):
        if path in ("", "$"):
            return [json.dumps(data, sort_keys=True)] if data == {} else []
        return []

    if path in ("", "$"):
        return [json.dumps(data, sort_keys=True)]

    results: list[str] = []
    _extract_values(data, path, results)
    return results


def _extract_values(data: Any, path: str, results: list[str]) -> None:
    """Recursively extract values at path."""
    if not path:
        _add_value(data, results)
        return

    # Handle brace expansion {a,b}
    if path.startswith("{") and "}" in path:
        end = path.index("}")
        fields = path[1:end].split(",")
        rest = path[end + 1:].lstrip(".")
        for field in fields:
            full_path = f"{field}.{rest}" if rest else field
            _extract_values(data, full_path, results)
        return

    # Handle invalid brace patterns
    if path.startswith("{") and "}" not in path:
        return

    # Split path into first segment and rest
    if "." in path:
        idx = path.index(".")
        first = path[:idx]
        rest = path[idx + 1:]
    else:
        first = path
        rest = ""

    # Handle array indexing
    if "[" in first:
        bracket_start = first.index("[")
        key = first[:bracket_start]
        bracket_content = first[bracket_start + 1:-1] if first.endswith("]") else ""

        # Invalid bracket syntax
        if not first.endswith("]"):
            return

        # Get the array/dict
        if key:
            if not isinstance(data, dict) or key not in data:
                return
            data = data[key]

        if not isinstance(data, (list, tuple)):
            return

        # Empty brackets
        if not bracket_content:
            return

        # Wildcard
        if bracket_content == "*":
            for item in data:
                _extract_values(item, rest, results)
            return

        # Invalid index (contains braces)
        if "{" in bracket_content:
            return

        # Numeric index
        try:
            idx_val = int(bracket_content)
            if -len(data) <= idx_val < len(data):
                _extract_values(data[idx_val], rest, results)
        except ValueError:
            return
        return

    # Handle wildcards
    if first == "*":
        if isinstance(data, dict):
            for value in data.values():
                _extract_values(value, rest, results)
        return

    # Regular key access
    if isinstance(data, dict) and first in data:
        _extract_values(data[first], rest, results)


def _add_value(value: Any, results: list[str]) -> None:
    """Add a value to results, converting to string."""
    if value is None:
        return
    if isinstance(value, str):
        results.append(value)
    elif isinstance(value, bool):
        results.append(str(value).lower())
    elif isinstance(value, (int, float)):
        # Don't include boolean 0
        if value == 0 and isinstance(value, int):
            results.append("0")
        elif value == 0.0:
            results.append("0.0")
        else:
            results.append(str(value))
    elif isinstance(value, (list, dict)):
        results.append(json.dumps(value, sort_keys=True))


class BaseStore(abc.ABC):
    """Base class for stores."""

    @property
    def index_config(self) -> Optional[dict[str, Any]]:
        """Get the index configuration."""
        return getattr(self, "_index_config", None)

    @abc.abstractmethod
    def batch(self, ops: Iterable[Op]) -> list[Result]:
        """Execute a batch of operations."""
        ...

    async def abatch(self, ops: Iterable[Op]) -> list[Result]:
        """Execute a batch of operations asynchronously."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.batch, list(ops)
        )

    def get(
        self,
        namespace: Tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool = True,
    ) -> Optional[Item]:
        """Get an item by namespace and key."""
        results = self.batch([GetOp(namespace, key, refresh_ttl)])
        return results[0]

    async def aget(
        self,
        namespace: Tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool = True,
    ) -> Optional[Item]:
        """Get an item by namespace and key asynchronously."""
        results = await self.abatch([GetOp(namespace, key, refresh_ttl)])
        return results[0]

    def put(
        self,
        namespace: Tuple[str, ...],
        key: str,
        value: dict[str, Any],
        *,
        index: Union[bool, list[str]] = True,
    ) -> None:
        """Put an item."""
        _validate_namespace(namespace)
        self.batch([PutOp(namespace, key, value, index)])

    async def aput(
        self,
        namespace: Tuple[str, ...],
        key: str,
        value: dict[str, Any],
        *,
        index: Union[bool, list[str]] = True,
    ) -> None:
        """Put an item asynchronously."""
        _validate_namespace(namespace)
        await self.abatch([PutOp(namespace, key, value, index)])

    def delete(
        self,
        namespace: Tuple[str, ...],
        key: str,
    ) -> None:
        """Delete an item."""
        self.batch([PutOp(namespace, key, None)])

    async def adelete(
        self,
        namespace: Tuple[str, ...],
        key: str,
    ) -> None:
        """Delete an item asynchronously."""
        await self.abatch([PutOp(namespace, key, None)])

    def search(
        self,
        namespace_prefix: Tuple[str, ...],
        *,
        query: Optional[str] = None,
        filter: Optional[dict[str, Any]] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> list[Item]:
        """Search for items."""
        results = self.batch(
            [SearchOp(namespace_prefix, filter, limit, offset, query)]
        )
        return results[0] or []

    async def asearch(
        self,
        namespace_prefix: Tuple[str, ...],
        *,
        query: Optional[str] = None,
        filter: Optional[dict[str, Any]] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> list[Item]:
        """Search for items asynchronously."""
        results = await self.abatch(
            [SearchOp(namespace_prefix, filter, limit, offset, query)]
        )
        return results[0] or []

    def list_namespaces(
        self,
        *,
        prefix: Optional[Tuple[str, ...]] = None,
        suffix: Optional[Tuple[str, ...]] = None,
        max_depth: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Tuple[str, ...]]:
        """List namespaces."""
        results = self.batch(
            [ListNamespacesOp(prefix, suffix, max_depth, limit, offset)]
        )
        return results[0] or []

    async def alist_namespaces(
        self,
        *,
        prefix: Optional[Tuple[str, ...]] = None,
        suffix: Optional[Tuple[str, ...]] = None,
        max_depth: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Tuple[str, ...]]:
        """List namespaces asynchronously."""
        results = await self.abatch(
            [ListNamespacesOp(prefix, suffix, max_depth, limit, offset)]
        )
        return results[0] or []


class AsyncBatchedBaseStore(BaseStore):
    """Base store that batches async operations."""

    def __init__(self) -> None:
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._task: Optional[asyncio.Task] = None
        self._queue: asyncio.Queue = asyncio.Queue()
        self._pending: dict[int, asyncio.Future] = {}
        self._lock = asyncio.Lock()

    def _ensure_task(self) -> None:
        """Ensure the background task is running."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return

        if self._loop is not loop:
            self._loop = loop
            self._task = None
            self._queue = asyncio.Queue()

        if self._task is None or self._task.done():
            self._task = loop.create_task(self._batch_worker())

    async def _batch_worker(self) -> None:
        """Background worker that processes batched operations."""
        while True:
            try:
                # Wait for operations
                ops_with_futures: list[tuple[Op, asyncio.Future]] = []

                # Get at least one operation
                op, future = await self._queue.get()
                ops_with_futures.append((op, future))

                # Drain the queue for more operations
                await asyncio.sleep(0)
                while not self._queue.empty():
                    try:
                        op, future = self._queue.get_nowait()
                        ops_with_futures.append((op, future))
                    except asyncio.QueueEmpty:
                        break

                # Deduplicate operations
                unique_ops: list[Op] = []
                op_to_futures: dict[int, list[asyncio.Future]] = {}

                for op, future in ops_with_futures:
                    op_hash = hash(op) if hasattr(op, "__hash__") else id(op)

                    # For PutOp, use the last value
                    if isinstance(op, PutOp):
                        # Check if we already have this key
                        found = False
                        for i, existing_op in enumerate(unique_ops):
                            if isinstance(existing_op, PutOp) and existing_op.namespace == op.namespace and existing_op.key == op.key:
                                unique_ops[i] = op  # Replace with newer value
                                op_hash = hash(unique_ops[i])
                                found = True
                                break
                        if not found:
                            unique_ops.append(op)
                    elif op not in unique_ops:
                        unique_ops.append(op)

                    if op_hash not in op_to_futures:
                        op_to_futures[op_hash] = []
                    op_to_futures[op_hash].append(future)

                # Execute batch
                try:
                    results = await self.abatch(unique_ops)

                    # Distribute results
                    for op, result in zip(unique_ops, results):
                        op_hash = hash(op) if hasattr(op, "__hash__") else id(op)
                        for future in op_to_futures.get(op_hash, []):
                            if not future.done():
                                future.set_result(result)
                except Exception as e:
                    # Distribute error
                    for futures in op_to_futures.values():
                        for future in futures:
                            if not future.done():
                                future.set_exception(e)

            except asyncio.CancelledError:
                break
            except Exception:
                # Continue processing on errors
                pass

    async def _enqueue_op(self, op: Op) -> Any:
        """Enqueue an operation and wait for result."""
        self._ensure_task()

        loop = asyncio.get_running_loop()
        future = loop.create_future()

        await self._queue.put((op, future))
        return await future

    async def aget(
        self,
        namespace: Tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool = True,
    ) -> Optional[Item]:
        """Get an item asynchronously."""
        return await self._enqueue_op(GetOp(namespace, key, refresh_ttl))

    async def aput(
        self,
        namespace: Tuple[str, ...],
        key: str,
        value: dict[str, Any],
        *,
        index: Union[bool, list[str]] = True,
    ) -> None:
        """Put an item asynchronously."""
        _validate_namespace(namespace)
        await self._enqueue_op(PutOp(namespace, key, value, index))

    async def adelete(
        self,
        namespace: Tuple[str, ...],
        key: str,
    ) -> None:
        """Delete an item asynchronously."""
        await self._enqueue_op(PutOp(namespace, key, None))

    async def asearch(
        self,
        namespace_prefix: Tuple[str, ...],
        *,
        query: Optional[str] = None,
        filter: Optional[dict[str, Any]] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> list[Item]:
        """Search for items asynchronously."""
        result = await self._enqueue_op(
            SearchOp(namespace_prefix, filter, limit, offset, query)
        )
        return result or []

    async def alist_namespaces(
        self,
        *,
        prefix: Optional[Tuple[str, ...]] = None,
        suffix: Optional[Tuple[str, ...]] = None,
        max_depth: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Tuple[str, ...]]:
        """List namespaces asynchronously."""
        result = await self._enqueue_op(
            ListNamespacesOp(prefix, suffix, max_depth, limit, offset)
        )
        return result or []


# Re-export AsyncBatchedBaseStore
__all__ = [
    "AsyncBatchedBaseStore",
    "BaseStore",
    "GetOp",
    "InvalidNamespaceError",
    "Item",
    "ListNamespacesOp",
    "MatchCondition",
    "Op",
    "PutOp",
    "Result",
    "SearchOp",
    "TTLConfig",
    "get_text_at_path",
]
