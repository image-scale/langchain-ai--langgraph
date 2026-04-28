"""Pregel execution loop."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class PregelLoop:
    """Sync execution loop for Pregel graphs."""

    def __init__(
        self,
        *,
        checkpointer=None,
        nodes=None,
        edges=None,
    ) -> None:
        self.checkpointer = checkpointer
        self.nodes = nodes or {}
        self.edges = edges or {}

    def run(self, input_data: Any, config: Optional[Dict] = None) -> Any:
        """Run the execution loop."""
        raise NotImplementedError("PregelLoop.run not implemented")


# Alias for backwards compatibility
SyncPregelLoop = PregelLoop


class AsyncPregelLoop:
    """Async execution loop for Pregel graphs."""

    def __init__(
        self,
        *,
        checkpointer=None,
        nodes=None,
        edges=None,
    ) -> None:
        self.checkpointer = checkpointer
        self.nodes = nodes or {}
        self.edges = edges or {}

    async def run(self, input_data: Any, config: Optional[Dict] = None) -> Any:
        """Run the execution loop asynchronously."""
        raise NotImplementedError("AsyncPregelLoop.run not implemented")


__all__ = ["AsyncPregelLoop", "PregelLoop", "SyncPregelLoop"]
