"""LangGraph managed values."""

from __future__ import annotations

from typing import Any


class RemainingSteps:
    """A managed value that tracks remaining steps."""

    def __init__(self, value: int = 0) -> None:
        self._value = value

    @property
    def value(self) -> int:
        return self._value

    def __int__(self) -> int:
        return self._value


__all__ = ["RemainingSteps"]
