"""Async queue utilities for LangGraph."""

from __future__ import annotations

import asyncio
from typing import Any, Generic, Optional, TypeVar

T = TypeVar("T")


class AsyncQueue(Generic[T]):
    """Async queue for task coordination."""

    def __init__(self, maxsize: int = 0) -> None:
        self._queue: asyncio.Queue[T] = asyncio.Queue(maxsize=maxsize)
        self._finished = asyncio.Event()

    async def put(self, item: T) -> None:
        """Put an item into the queue."""
        await self._queue.put(item)

    async def get(self) -> T:
        """Get an item from the queue."""
        return await self._queue.get()

    def put_nowait(self, item: T) -> None:
        """Put an item into the queue without waiting."""
        self._queue.put_nowait(item)

    def get_nowait(self) -> T:
        """Get an item from the queue without waiting."""
        return self._queue.get_nowait()

    def empty(self) -> bool:
        """Check if the queue is empty."""
        return self._queue.empty()

    def full(self) -> bool:
        """Check if the queue is full."""
        return self._queue.full()

    def qsize(self) -> int:
        """Get the size of the queue."""
        return self._queue.qsize()

    def task_done(self) -> None:
        """Mark a task as done."""
        self._queue.task_done()

    async def join(self) -> None:
        """Wait for all tasks to be done."""
        await self._queue.join()

    def finish(self) -> None:
        """Mark the queue as finished."""
        self._finished.set()

    def is_finished(self) -> bool:
        """Check if the queue is finished."""
        return self._finished.is_set()

    async def wait_finished(self) -> None:
        """Wait for the queue to be finished."""
        await self._finished.wait()


__all__ = ["AsyncQueue"]
