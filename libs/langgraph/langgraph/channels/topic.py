"""Topic channel for pub/sub messaging."""

from __future__ import annotations

from typing import Any, Generic, List, TypeVar

T = TypeVar("T")


class Topic(Generic[T]):
    """A pub/sub topic channel."""

    def __init__(self) -> None:
        self._values: List[T] = []

    @property
    def values(self) -> List[T]:
        return self._values

    def publish(self, value: T) -> None:
        self._values.append(value)

    def consume(self) -> List[T]:
        values = self._values
        self._values = []
        return values

    def reset(self) -> None:
        self._values = []
