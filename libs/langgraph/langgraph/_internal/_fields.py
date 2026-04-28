"""Field utilities for LangGraph."""

from __future__ import annotations

from typing import Any, Dict, Optional, Type, Union, get_args, get_origin, get_type_hints


def get_field_type(cls: Type, field_name: str) -> Optional[Type]:
    """Get the type of a field from a class."""
    try:
        hints = get_type_hints(cls)
        return hints.get(field_name)
    except Exception:
        return None


def get_field_default(cls: Type, field_name: str) -> Any:
    """Get the default value of a field from a class."""
    if hasattr(cls, "__dataclass_fields__"):
        fields = cls.__dataclass_fields__
        if field_name in fields:
            field = fields[field_name]
            if field.default is not field.default_factory:
                return field.default
            if field.default_factory is not None:
                return field.default_factory()
    return None


def get_channel_name(field_name: str) -> str:
    """Get the channel name for a field."""
    return field_name


def is_annotated_field(field_type: Any) -> bool:
    """Check if a field type is an Annotated type."""
    return hasattr(field_type, "__metadata__")


def get_annotated_metadata(field_type: Any) -> tuple:
    """Get metadata from an Annotated type."""
    if hasattr(field_type, "__metadata__"):
        return field_type.__metadata__
    return ()


def _is_optional_type(type_: Any) -> bool:
    """Check if a type is Optional[T] (i.e., Union[T, None])."""
    origin = get_origin(type_)
    if origin is Union:
        args = get_args(type_)
        return type(None) in args
    return False


def get_enhanced_type_hints(cls: Type) -> Dict[str, Any]:
    """Get type hints with enhanced handling for special cases.

    This function handles TypedDict, dataclasses, and regular classes,
    and properly resolves Annotated types.
    """
    try:
        hints = get_type_hints(cls, include_extras=True)
        return hints
    except Exception:
        # Fall back to __annotations__ if get_type_hints fails
        return getattr(cls, "__annotations__", {})


__all__ = [
    "_is_optional_type",
    "get_annotated_metadata",
    "get_channel_name",
    "get_enhanced_type_hints",
    "get_field_default",
    "get_field_type",
    "is_annotated_field",
]
