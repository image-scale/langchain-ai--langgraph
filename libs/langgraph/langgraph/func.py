"""LangGraph function decorators."""

from __future__ import annotations

import functools
from typing import Any, Callable, Optional, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


def entrypoint(
    func: Optional[F] = None,
    *,
    checkpointer: Optional[Any] = None,
) -> F:
    """Decorator to mark a function as a graph entrypoint."""

    def decorator(fn: F) -> F:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)

        wrapper._langgraph_entrypoint = True
        wrapper._langgraph_checkpointer = checkpointer
        return wrapper  # type: ignore

    if func is not None:
        return decorator(func)

    return decorator  # type: ignore


def task(
    func: Optional[F] = None,
    *,
    retry: Optional[Any] = None,
) -> F:
    """Decorator to mark a function as a graph task."""

    def decorator(fn: F) -> F:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)

        wrapper._langgraph_task = True
        wrapper._langgraph_retry = retry
        return wrapper  # type: ignore

    if func is not None:
        return decorator(func)

    return decorator  # type: ignore


__all__ = ["entrypoint", "task"]
