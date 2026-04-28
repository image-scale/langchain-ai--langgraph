"""LangGraph errors and exceptions."""

from __future__ import annotations

from typing import Any, Optional, Sequence


class GraphBubbleUp(Exception):
    """Base exception for control flow in graphs."""

    pass


class GraphInterrupt(GraphBubbleUp):
    """Exception raised when a graph is interrupted."""

    def __init__(
        self,
        value: Any = None,
        *,
        ns: Optional[str] = None,
    ) -> None:
        self.value = value
        self.ns = ns
        super().__init__(value)


class NodeInterrupt(GraphInterrupt):
    """Deprecated: Use GraphInterrupt instead."""

    pass


class EmptyChannelError(ValueError):
    """Raised when reading from an empty channel."""

    pass


class InvalidUpdateError(ValueError):
    """Raised when an invalid update is attempted."""

    pass


class GraphRecursionError(RecursionError):
    """Raised when graph recursion limit is exceeded."""

    pass


class ParentCommand(Exception):
    """Exception to send a command to the parent graph."""

    def __init__(self, command: Any) -> None:
        self.command = command
        super().__init__()


__all__ = [
    "EmptyChannelError",
    "GraphBubbleUp",
    "GraphInterrupt",
    "GraphRecursionError",
    "InvalidUpdateError",
    "NodeInterrupt",
    "ParentCommand",
]
