"""Serialization utilities for LangGraph."""

from __future__ import annotations

from typing import Any, Callable, List, Optional, Sequence, Tuple, Type

# Import from checkpoint's serde
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer


def _default_encoder(obj: Any) -> Any:
    """Default encoder for JSON serialization."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "__dict__"):
        return obj.__dict__
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _default_decoder(data: Any) -> Any:
    """Default decoder for JSON deserialization."""
    return data


def create_serde(
    *,
    encoder: Optional[Callable[[Any], Any]] = None,
    decoder: Optional[Callable[[Any], Any]] = None,
) -> JsonPlusSerializer:
    """Create a serializer/deserializer."""
    return JsonPlusSerializer()


def collect_allowlist_from_schemas(
    *schemas: Type,
) -> List[Tuple[str, str]]:
    """Collect msgpack allowlist from schemas.

    This extracts type information from the schemas to build an allowlist
    of types that should be allowed during msgpack deserialization.
    """
    allowlist: List[Tuple[str, str]] = []

    for schema in schemas:
        if schema is None:
            continue

        # Get the module and name for the schema
        module = getattr(schema, "__module__", "")
        name = getattr(schema, "__name__", "")

        if module and name:
            allowlist.append((module, name))

        # Also collect from type hints if available
        if hasattr(schema, "__annotations__"):
            for field_type in schema.__annotations__.values():
                if hasattr(field_type, "__module__") and hasattr(field_type, "__name__"):
                    field_module = field_type.__module__
                    field_name = field_type.__name__
                    if field_module and field_name:
                        allowlist.append((field_module, field_name))

    return allowlist


# Curated allowlist for core LangGraph types
curated_core_allowlist: List[Tuple[str, str]] = [
    ("builtins", "str"),
    ("builtins", "int"),
    ("builtins", "float"),
    ("builtins", "bool"),
    ("builtins", "list"),
    ("builtins", "dict"),
    ("builtins", "tuple"),
    ("builtins", "set"),
    ("builtins", "bytes"),
    ("builtins", "NoneType"),
    ("datetime", "datetime"),
    ("datetime", "date"),
    ("datetime", "time"),
    ("uuid", "UUID"),
    ("decimal", "Decimal"),
]


__all__ = [
    "JsonPlusSerializer",
    "_default_decoder",
    "_default_encoder",
    "collect_allowlist_from_schemas",
    "create_serde",
    "curated_core_allowlist",
]
