"""Pregel - Graph execution engine."""

from __future__ import annotations

from langgraph.pregel._checkpoint import channels_from_checkpoint, copy_checkpoint, empty_checkpoint
from langgraph.pregel._loop import AsyncPregelLoop, PregelLoop
from langgraph.pregel._runner import PregelRunner

# NodeBuilder and Pregel are the main classes
class NodeBuilder:
    """Builder for nodes in a Pregel graph."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._action = None

    def __call__(self, action):
        """Set the action for this node."""
        self._action = action
        return self


class Pregel:
    """Pregel graph execution engine."""

    def __init__(
        self,
        *,
        nodes=None,
        edges=None,
        checkpointer=None,
        interrupt_before=None,
        interrupt_after=None,
    ) -> None:
        self.nodes = nodes or {}
        self.edges = edges or {}
        self.checkpointer = checkpointer
        self.interrupt_before = interrupt_before or []
        self.interrupt_after = interrupt_after or []

    def invoke(self, input_data, config=None):
        """Invoke the graph."""
        raise NotImplementedError("Pregel.invoke not implemented")

    async def ainvoke(self, input_data, config=None):
        """Invoke the graph asynchronously."""
        raise NotImplementedError("Pregel.ainvoke not implemented")

    def stream(self, input_data, config=None):
        """Stream the graph execution."""
        raise NotImplementedError("Pregel.stream not implemented")

    async def astream(self, input_data, config=None):
        """Stream the graph execution asynchronously."""
        raise NotImplementedError("Pregel.astream not implemented")


__all__ = [
    "AsyncPregelLoop",
    "NodeBuilder",
    "Pregel",
    "PregelLoop",
    "PregelRunner",
    "channels_from_checkpoint",
    "copy_checkpoint",
    "empty_checkpoint",
]
