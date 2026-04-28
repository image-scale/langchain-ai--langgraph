"""Ephemeral value channel."""

from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar

T = TypeVar("T")


class EphemeralValue(Generic[T]):
    """A channel that holds a value for one step only."""

    def __init__(self) -> None:
        self._value: Optional[T] = None
        self._has_value: bool = False

    @property
    def value(self) -> Optional[T]:
        return self._value

    @property
    def has_value(self) -> bool:
        return self._has_value

    def update(self, value: T) -> None:
        self._value = value
        self._has_value = True

    def consume(self) -> Optional[T]:
        value = self._value
        self._value = None
        self._has_value = False
        return value

    def reset(self) -> None:
        self._value = None
        self._has_value = False
