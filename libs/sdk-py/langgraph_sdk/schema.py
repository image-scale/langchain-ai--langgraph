"""SDK schema types."""

from __future__ import annotations

from typing import Any, Dict, List, NamedTuple, Optional, Protocol, TypedDict, Union


class StreamPart(NamedTuple):
    """A stream part from the API."""

    event: str
    data: Any


class ValuesStreamPart(TypedDict):
    """Values stream part."""

    values: Dict[str, Any]


class UpdatesStreamPart(TypedDict):
    """Updates stream part."""

    updates: Dict[str, Any]


class CustomStreamPart(TypedDict):
    """Custom stream part."""

    data: Any


class CheckpointPayload(TypedDict, total=False):
    """Checkpoint payload."""

    checkpoint_id: str
    checkpoint_ns: str
    thread_id: str


class CheckpointsStreamPart(TypedDict):
    """Checkpoints stream part."""

    checkpoint: CheckpointPayload


class TaskPayload(TypedDict, total=False):
    """Task payload."""

    task_id: str
    name: str
    path: str


class TaskResultPayload(TypedDict, total=False):
    """Task result payload."""

    task_id: str
    result: Any
    error: Optional[str]


class TasksStreamPart(TypedDict):
    """Tasks stream part."""

    tasks: List[Union[TaskPayload, TaskResultPayload]]


class DebugPayload(TypedDict, total=False):
    """Debug payload."""

    type: str
    data: Any


class DebugStreamPart(TypedDict):
    """Debug stream part."""

    debug: DebugPayload


class RunMetadataPayload(TypedDict, total=False):
    """Run metadata payload."""

    run_id: str
    thread_id: str
    assistant_id: str


class MetadataStreamPart(TypedDict):
    """Metadata stream part."""

    metadata: RunMetadataPayload


StreamPartV2 = Union[
    ValuesStreamPart,
    UpdatesStreamPart,
    CustomStreamPart,
    CheckpointsStreamPart,
    TasksStreamPart,
    DebugStreamPart,
    MetadataStreamPart,
]


class _BaseModelLike(Protocol):
    """Protocol for pydantic-like models."""

    def model_dump(self) -> Dict[str, Any]:
        ...


class _DataclassLike(Protocol):
    """Protocol for dataclass-like objects."""

    __dataclass_fields__: Dict[str, Any]
