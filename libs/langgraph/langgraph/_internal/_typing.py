"""Internal typing utilities for LangGraph."""

from __future__ import annotations

from typing import Any, TypeVar

# Sentinel for missing values
class _MissingType:
    """Sentinel for missing values."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "MISSING"

    def __bool__(self) -> bool:
        return False


MISSING = _MissingType()

T = TypeVar("T")

__all__ = ["MISSING", "T"]
