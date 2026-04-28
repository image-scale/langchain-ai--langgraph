"""Tool node for LangGraph."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Sequence, TypedDict, Union

# Template for tool call error messages
TOOL_CALL_ERROR_TEMPLATE = "Error in tool '{tool_name}': {error}"


class InjectedState:
    """Marker for injected state in tool functions."""

    def __init__(self, key: Optional[str] = None) -> None:
        self.key = key


class InjectedStore:
    """Marker for injected store in tool functions."""

    pass


class ToolCallRequest(TypedDict, total=False):
    """Request for a tool call."""

    name: str
    args: Dict[str, Any]
    id: str
    type: str


class ToolInvocationError(Exception):
    """Error during tool invocation."""

    def __init__(self, message: str, tool_call_id: Optional[str] = None) -> None:
        super().__init__(message)
        self.tool_call_id = tool_call_id


class ToolRuntime:
    """Runtime configuration for tool execution."""

    def __init__(
        self,
        *,
        max_concurrency: int = 5,
        retry_on_error: bool = False,
    ) -> None:
        self.max_concurrency = max_concurrency
        self.retry_on_error = retry_on_error


class ToolNode:
    """A node that executes tools."""

    def __init__(
        self,
        tools: Sequence[Callable],
        *,
        name: str = "tools",
        tags: Optional[List[str]] = None,
        handle_tool_errors: bool = True,
        messages_key: str = "messages",
    ) -> None:
        self.tools = {self._get_tool_name(t): t for t in tools}
        self.name = name
        self.tags = tags or []
        self.handle_tool_errors = handle_tool_errors
        self.messages_key = messages_key

    @staticmethod
    def _get_tool_name(tool: Callable) -> str:
        """Get the name of a tool."""
        if hasattr(tool, "name"):
            return tool.name
        return getattr(tool, "__name__", str(tool))

    def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tools based on the state."""
        messages = state.get(self.messages_key, [])
        results = []

        for message in messages:
            if hasattr(message, "tool_calls"):
                for tool_call in message.tool_calls:
                    tool_name = tool_call.get("name", "")
                    if tool_name in self.tools:
                        tool = self.tools[tool_name]
                        try:
                            result = tool(**tool_call.get("args", {}))
                            results.append(result)
                        except Exception as e:
                            if self.handle_tool_errors:
                                results.append(str(e))
                            else:
                                raise

        return {self.messages_key: results}


def tools_condition(state: Dict[str, Any], messages_key: str = "messages") -> str:
    """Condition function to determine if tools should be called.

    Returns "tools" if the last message has tool calls, otherwise "end".
    """
    messages = state.get(messages_key, [])
    if messages:
        last_message = messages[-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
    return "end"


__all__ = [
    "InjectedState",
    "InjectedStore",
    "TOOL_CALL_ERROR_TEMPLATE",
    "ToolCallRequest",
    "ToolInvocationError",
    "ToolNode",
    "ToolRuntime",
    "tools_condition",
]
