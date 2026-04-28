"""LangGraph state graph implementation."""

from __future__ import annotations

import inspect
import warnings
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    Type,
    TypeVar,
    Union,
    get_type_hints,
)

from langgraph.constants import END, START

# Define RunnableConfig locally to avoid langchain_core dependency
RunnableConfig = Dict[str, Any]


class Runnable:
    """Base class for runnable components."""
    pass


from langgraph.types import Send


def _get_node_name(node: Any) -> str:
    """Get the name of a node."""
    if isinstance(node, str):
        return node
    if hasattr(node, "__name__"):
        return node.__name__
    return str(node)


def _is_field_channel(field: Any) -> bool:
    """Check if a field is a channel annotation."""
    # Check for Annotated types with channel metadata
    if hasattr(field, "__metadata__"):
        for meta in field.__metadata__:
            if hasattr(meta, "__channel__"):
                return True
    return False


def _warn_invalid_state_schema(schema: Any) -> None:
    """Warn about invalid state schema."""
    if schema is not None and not isinstance(schema, type):
        warnings.warn(
            f"State schema should be a type, got {type(schema)}",
            stacklevel=3,
        )


class CompiledStateGraph(Runnable):
    """A compiled state graph that can be executed."""

    def __init__(
        self,
        graph: "StateGraph",
        *,
        checkpointer: Optional[Any] = None,
        interrupt_before: Optional[Sequence[str]] = None,
        interrupt_after: Optional[Sequence[str]] = None,
    ) -> None:
        self._graph = graph
        self.checkpointer = checkpointer
        self.interrupt_before = interrupt_before or []
        self.interrupt_after = interrupt_after or []

    def invoke(
        self,
        input: Any,
        config: Optional[RunnableConfig] = None,
        **kwargs,
    ) -> Any:
        """Execute the graph."""
        raise NotImplementedError("Graph execution not implemented")

    async def ainvoke(
        self,
        input: Any,
        config: Optional[RunnableConfig] = None,
        **kwargs,
    ) -> Any:
        """Execute the graph asynchronously."""
        raise NotImplementedError("Graph execution not implemented")

    def stream(
        self,
        input: Any,
        config: Optional[RunnableConfig] = None,
        **kwargs,
    ):
        """Stream graph execution."""
        raise NotImplementedError("Graph streaming not implemented")

    async def astream(
        self,
        input: Any,
        config: Optional[RunnableConfig] = None,
        **kwargs,
    ):
        """Stream graph execution asynchronously."""
        raise NotImplementedError("Graph streaming not implemented")

    def get_state(self, config: RunnableConfig) -> Any:
        """Get the current state."""
        raise NotImplementedError

    async def aget_state(self, config: RunnableConfig) -> Any:
        """Get the current state asynchronously."""
        raise NotImplementedError

    def get_state_history(self, config: RunnableConfig):
        """Get state history."""
        raise NotImplementedError

    async def aget_state_history(self, config: RunnableConfig):
        """Get state history asynchronously."""
        raise NotImplementedError

    def update_state(self, config: RunnableConfig, values: Any) -> RunnableConfig:
        """Update the state."""
        raise NotImplementedError

    async def aupdate_state(self, config: RunnableConfig, values: Any) -> RunnableConfig:
        """Update the state asynchronously."""
        raise NotImplementedError


class StateGraph:
    """A graph that manages state transitions."""

    def __init__(
        self,
        state_schema: Optional[Type] = None,
        config_schema: Optional[Type] = None,
        *,
        input: Optional[Type] = None,
        output: Optional[Type] = None,
    ) -> None:
        _warn_invalid_state_schema(state_schema)

        self.state_schema = state_schema
        self.config_schema = config_schema
        self.input_schema = input
        self.output_schema = output
        self._nodes: Dict[str, Any] = {}
        self._edges: Dict[str, List[str]] = {}
        self._conditional_edges: Dict[str, List[Tuple[Callable, Mapping[str, str]]]] = {}
        self._entry_point: Optional[str] = None

    def add_node(
        self,
        name: str,
        action: Optional[Callable] = None,
        *,
        retry: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "StateGraph":
        """Add a node to the graph."""
        if action is None:
            # Decorator usage
            def decorator(fn: Callable) -> Callable:
                self._nodes[name] = fn
                return fn

            return decorator  # type: ignore

        self._nodes[name] = action
        return self

    def add_edge(
        self,
        source: str,
        target: str,
    ) -> "StateGraph":
        """Add an edge between nodes."""
        if source not in self._edges:
            self._edges[source] = []
        self._edges[source].append(target)
        return self

    def add_conditional_edges(
        self,
        source: str,
        path: Callable,
        path_map: Optional[Mapping[str, str]] = None,
        then: Optional[str] = None,
    ) -> "StateGraph":
        """Add conditional edges from a node."""
        if source not in self._conditional_edges:
            self._conditional_edges[source] = []

        if path_map is None:
            path_map = {}

        self._conditional_edges[source].append((path, path_map))

        if then:
            # Add edges from all path_map targets to then
            for target in path_map.values():
                self.add_edge(target, then)

        return self

    def set_entry_point(self, key: str) -> "StateGraph":
        """Set the entry point of the graph."""
        self._entry_point = key
        self.add_edge(START, key)
        return self

    def set_finish_point(self, key: str) -> "StateGraph":
        """Set the finish point of the graph."""
        self.add_edge(key, END)
        return self

    def compile(
        self,
        *,
        checkpointer: Optional[Any] = None,
        interrupt_before: Optional[Sequence[str]] = None,
        interrupt_after: Optional[Sequence[str]] = None,
    ) -> CompiledStateGraph:
        """Compile the graph for execution."""
        return CompiledStateGraph(
            self,
            checkpointer=checkpointer,
            interrupt_before=interrupt_before,
            interrupt_after=interrupt_after,
        )


__all__ = [
    "CompiledStateGraph",
    "StateGraph",
    "_get_node_name",
    "_is_field_channel",
    "_warn_invalid_state_schema",
]
