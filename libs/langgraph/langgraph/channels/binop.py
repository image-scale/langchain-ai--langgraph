"""Binary operator aggregate channel."""

from __future__ import annotations

from typing import Any, Callable, Generic, Optional, TypeVar

T = TypeVar("T")


class BinaryOperatorAggregate(Generic[T]):
    """A channel that aggregates values using a binary operator."""

    def __init__(
        self,
        operator: Callable[[T, T], T],
        *,
        default: Optional[T] = None,
    ) -> None:
        self.operator = operator
        self.default = default
        self._value: Optional[T] = default

    @property
    def value(self) -> Optional[T]:
        return self._value

    def update(self, value: T) -> None:
        if self._value is None:
            self._value = value
        else:
            self._value = self.operator(self._value, value)

    def reset(self) -> None:
        self._value = self.default
