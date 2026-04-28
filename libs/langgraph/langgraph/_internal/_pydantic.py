"""Pydantic utilities for LangGraph."""

from __future__ import annotations

from typing import Any, Type


def is_supported_by_pydantic(type_: Type) -> bool:
    """Check if a type is supported by pydantic for serialization."""
    try:
        # Try to import pydantic
        import pydantic

        if hasattr(pydantic, "TypeAdapter"):
            # Pydantic v2
            try:
                pydantic.TypeAdapter(type_)
                return True
            except Exception:
                return False
        else:
            # Pydantic v1
            try:
                pydantic.parse_obj_as(type_, None)
                return True
            except Exception:
                return False
    except ImportError:
        return False


__all__ = ["is_supported_by_pydantic"]
