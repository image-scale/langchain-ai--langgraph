"""Last value channel."""

from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar

T = TypeVar("T")


class LastValue(Generic[T]):
    """A channel that holds the last written value."""

    def __init__(self, default: Optional[T] = None) -> None:
        self.default = default
        self._value: Optional[T] = default

    @property
    def value(self) -> Optional[T]:
        return self._value

    def update(self, value: T) -> None:
        self._value = value

    def reset(self) -> None:
        self._value = self.default
