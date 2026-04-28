"""LangGraph types and data classes."""

from __future__ import annotations

import dataclasses
from enum import Enum
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Literal,
    NamedTuple,
    Optional,
    Protocol,
    Sequence,
    Tuple,
    TypedDict,
    TypeVar,
    Union,
)

# Define RunnableConfig locally to avoid langchain_core dependency
RunnableConfig = Dict[str, Any]


class Durability(str, Enum):
    """Durability level for operations."""

    VOLATILE = "volatile"
    DURABLE = "durable"
    EPHEMERAL = "ephemeral"


@dataclasses.dataclass
class Send:
    """A message to send to a specific node."""

    node: str
    arg: Any

    def __hash__(self) -> int:
        return hash((self.node, id(self.arg)))

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, Send):
            return self.node == other.node and self.arg is other.arg
        return False


@dataclasses.dataclass
class Command:
    """A command to control graph execution."""

    resume: Optional[Any] = None
    goto: Optional[Union[str, Sequence[str], Send, Sequence[Send]]] = None
    graph: Optional[str] = None
    update: Optional[Dict[str, Any]] = None

    def __hash__(self) -> int:
        goto_hash = None
        if self.goto is not None:
            if isinstance(self.goto, str):
                goto_hash = hash(self.goto)
            elif isinstance(self.goto, Send):
                goto_hash = hash(self.goto)
            elif isinstance(self.goto, (list, tuple)):
                goto_hash = hash(tuple(
                    g if isinstance(g, str) else hash(g)
                    for g in self.goto
                ))
        return hash((id(self.resume), goto_hash, self.graph))


@dataclasses.dataclass
class Interrupt:
    """An interrupt in graph execution."""

    value: Any
    resumable: bool = True
    ns: Optional[str] = None

    def __hash__(self) -> int:
        return hash((id(self.value), self.resumable, self.ns))


def interrupt(value: Any) -> Interrupt:
    """Create an interrupt with a value."""
    return Interrupt(value=value)


@dataclasses.dataclass
class PregelTask:
    """A task in Pregel execution."""

    id: str
    name: str
    path: Tuple[str, ...]
    error: Optional[BaseException] = None
    interrupts: Sequence[Interrupt] = ()
    state: Optional[Any] = None
    result: Optional[Any] = None


@dataclasses.dataclass
class StateSnapshot:
    """A snapshot of graph state."""

    values: Dict[str, Any]
    next: Tuple[str, ...]
    config: RunnableConfig
    tasks: Tuple[PregelTask, ...]
    metadata: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None
    parent_config: Optional[RunnableConfig] = None


class StreamWriter(Protocol):
    """Protocol for stream writers."""

    def __call__(self, data: Any) -> None:
        """Write data to the stream."""
        ...


@dataclasses.dataclass
class RetryPolicy:
    """Retry policy configuration."""

    max_attempts: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0
    backoff_factor: float = 2.0
    retry_on: Optional[Sequence[type]] = None


@dataclasses.dataclass
class CachePolicy:
    """Cache policy configuration."""

    ttl: Optional[int] = None
    key: Optional[str] = None
    enabled: bool = True


class CheckpointPayload(TypedDict, total=False):
    """Payload for checkpoint operations."""

    checkpoint_id: str
    checkpoint_ns: str
    channel_values: Dict[str, Any]
    channel_versions: Dict[str, int]
    versions_seen: Dict[str, Dict[str, int]]


class CheckpointStreamPart(TypedDict, total=False):
    """Part of checkpoint data for streaming."""

    checkpoint_id: str
    checkpoint_ns: str
    data: bytes


@dataclasses.dataclass
class Overwrite:
    """Overwrite a channel value."""

    value: Any


@dataclasses.dataclass
class StateUpdate:
    """Update to graph state."""

    values: Dict[str, Any]
    as_node: Optional[str] = None


# Deprecated - use Command instead
class GraphOutput(TypedDict, total=False):
    """Deprecated: Output from a graph execution."""

    output: Any
    messages: List[Any]


class CustomStreamPart(TypedDict, total=False):
    """Custom stream part data."""

    type: str
    data: Any


class DebugPayload(TypedDict, total=False):
    """Payload for debug information."""

    task_id: str
    node_name: str
    timestamp: str
    data: Any


class DebugStreamPart(TypedDict, total=False):
    """Debug stream part data."""

    type: str
    timestamp: str
    step: int
    payload: DebugPayload


class MessagesStreamPart(TypedDict, total=False):
    """Messages stream part data."""

    type: str
    messages: List[Any]


class ValuesStreamPart(TypedDict, total=False):
    """Values stream part data."""

    type: str
    values: Dict[str, Any]


class UpdatesStreamPart(TypedDict, total=False):
    """Updates stream part data."""

    type: str
    node: str
    updates: Dict[str, Any]


class TasksStreamPart(TypedDict, total=False):
    """Tasks stream part data."""

    type: str
    tasks: List[Any]


class TaskPayload(TypedDict, total=False):
    """Payload for a task."""

    id: str
    name: str
    path: Tuple[str, ...]
    error: Optional[str]
    result: Optional[Any]


class TaskResultPayload(TypedDict, total=False):
    """Payload for a task result."""

    id: str
    name: str
    result: Any


# Generic StreamPart type - union of all stream part types
StreamPart = Union[
    CheckpointStreamPart,
    CustomStreamPart,
    DebugStreamPart,
    MessagesStreamPart,
    TasksStreamPart,
    UpdatesStreamPart,
    ValuesStreamPart,
]


__all__ = [
    "CachePolicy",
    "CheckpointPayload",
    "CheckpointStreamPart",
    "Command",
    "CustomStreamPart",
    "DebugPayload",
    "DebugStreamPart",
    "Durability",
    "GraphOutput",
    "Interrupt",
    "MessagesStreamPart",
    "Overwrite",
    "PregelTask",
    "RetryPolicy",
    "Send",
    "StateSnapshot",
    "StateUpdate",
    "StreamPart",
    "StreamWriter",
    "TaskPayload",
    "TaskResultPayload",
    "TasksStreamPart",
    "UpdatesStreamPart",
    "ValuesStreamPart",
    "interrupt",
]
