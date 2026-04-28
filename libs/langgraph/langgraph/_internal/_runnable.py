"""Runnable utilities for LangGraph."""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Callable, Optional, TypeVar, Union

T = TypeVar("T")


def is_async_callable(func: Any) -> bool:
    """Check if a function is an async callable."""
    if asyncio.iscoroutinefunction(func):
        return True
    if hasattr(func, "__call__"):
        return asyncio.iscoroutinefunction(func.__call__)
    return False


def is_async_generator(func: Any) -> bool:
    """Check if a function is an async generator."""
    if inspect.isasyncgenfunction(func):
        return True
    if hasattr(func, "__call__"):
        return inspect.isasyncgenfunction(func.__call__)
    return False


class RunnableCallable:
    """Wrapper for a callable that can be run."""

    def __init__(
        self,
        func: Callable,
        *,
        afunc: Optional[Callable] = None,
        name: Optional[str] = None,
        tags: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
        trace: bool = True,
        recurse: bool = True,
        **kwargs: Any,
    ) -> None:
        self.func = func
        self.afunc = afunc
        self.name = name or getattr(func, "__name__", "RunnableCallable")
        self.tags = tags or []
        self.metadata = metadata or {}
        self.trace = trace
        self.recurse = recurse
        self._kwargs = kwargs

    def invoke(self, input: Any, config: Optional[dict] = None) -> Any:
        """Invoke the callable."""
        return self.func(input)

    async def ainvoke(self, input: Any, config: Optional[dict] = None) -> Any:
        """Invoke the callable asynchronously."""
        if self.afunc is not None:
            return await self.afunc(input)
        return self.func(input)

    def __repr__(self) -> str:
        return f"RunnableCallable({self.name})"


__all__ = [
    "RunnableCallable",
    "is_async_callable",
    "is_async_generator",
]
