"""Validation node for LangGraph."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Type


class ValidationNode:
    """A node that validates state against a schema."""

    def __init__(
        self,
        schema: Type,
        *,
        name: str = "validate",
    ) -> None:
        self.schema = schema
        self.name = name

    def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate the state."""
        # Placeholder validation - would use pydantic or similar
        errors = []

        if hasattr(self.schema, "__annotations__"):
            for field, field_type in self.schema.__annotations__.items():
                if field not in state:
                    errors.append(f"Missing field: {field}")

        if errors:
            return {"validation_errors": errors}

        return state


__all__ = ["ValidationNode"]
