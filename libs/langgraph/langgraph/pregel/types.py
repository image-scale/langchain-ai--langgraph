"""Deprecated: Types from pregel.types are now in langgraph.types."""

from __future__ import annotations

import warnings

# Re-export from langgraph.types with deprecation warning
def __getattr__(name):
    from langgraph import types as _types

    if hasattr(_types, name):
        warnings.warn(
            "Importing from langgraph.pregel.types is deprecated. "
            "Please use 'from langgraph.types import ...' instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return getattr(_types, name)
    raise AttributeError(f"module 'langgraph.pregel.types' has no attribute {name!r}")


# For static analysis
StateSnapshot = None  # Will be dynamically imported

__all__ = ["StateSnapshot"]
