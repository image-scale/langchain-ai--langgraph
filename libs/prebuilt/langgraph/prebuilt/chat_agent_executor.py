"""Chat agent executor for LangGraph."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Sequence, Type, TypedDict, Union


class AgentState(TypedDict, total=False):
    """State for a chat agent."""

    messages: List[Any]
    next: str


class StructuredResponse(TypedDict, total=False):
    """Structured response from an agent."""

    response: Any
    tool_calls: List[Dict[str, Any]]


def create_react_agent(
    model: Any,
    tools: Sequence[Callable],
    *,
    messages_modifier: Optional[Callable] = None,
    state_schema: Optional[Type] = None,
    state_modifier: Optional[Callable] = None,
    checkpointer: Optional[Any] = None,
    interrupt_before: Optional[Sequence[str]] = None,
    interrupt_after: Optional[Sequence[str]] = None,
    debug: bool = False,
    version: str = "v2",
) -> Any:
    """Create a ReAct agent graph.

    Args:
        model: The language model to use.
        tools: The tools available to the agent.
        messages_modifier: Optional function to modify messages.
        state_schema: Optional state schema class.
        state_modifier: Optional function to modify state.
        checkpointer: Optional checkpointer for persistence.
        interrupt_before: Nodes to interrupt before.
        interrupt_after: Nodes to interrupt after.
        debug: Whether to enable debug mode.
        version: Version of the agent to create.

    Returns:
        A compiled StateGraph for the ReAct agent.
    """
    from langgraph.graph import StateGraph
    from langgraph.prebuilt.tool_node import ToolNode

    # Use provided schema or default AgentState
    schema = state_schema or AgentState

    # Create the graph
    graph = StateGraph(schema)

    # Add agent node
    def agent(state):
        messages = state.get("messages", [])
        # Placeholder - would call model here
        return {"messages": messages}

    # Add tool node
    tool_node = ToolNode(tools)

    graph.add_node("agent", agent)
    graph.add_node("tools", tool_node)

    # Add edges
    graph.set_entry_point("agent")

    def should_continue(state):
        messages = state.get("messages", [])
        if messages and hasattr(messages[-1], "tool_calls") and messages[-1].tool_calls:
            return "tools"
        return "end"

    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": "__end__"})
    graph.add_edge("tools", "agent")

    return graph.compile(
        checkpointer=checkpointer,
        interrupt_before=interrupt_before,
        interrupt_after=interrupt_after,
    )


__all__ = [
    "AgentState",
    "StructuredResponse",
    "create_react_agent",
]
