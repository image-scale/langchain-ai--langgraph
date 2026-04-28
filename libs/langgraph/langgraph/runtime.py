"""LangGraph runtime utilities."""

from __future__ import annotations

from typing import Any, Optional


class Runtime:
    """Runtime context for graph execution."""

    def __init__(self) -> None:
        self._context: dict = {}

    def get(self, key: str, default: Any = None) -> Any:
        return self._context.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._context[key] = value


_current_runtime: Optional[Runtime] = None


def get_runtime() -> Runtime:
    """Get the current runtime context."""
    global _current_runtime
    if _current_runtime is None:
        _current_runtime = Runtime()
    return _current_runtime


__all__ = ["Runtime", "get_runtime"]
