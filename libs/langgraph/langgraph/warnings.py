"""LangGraph warnings."""

from __future__ import annotations


class LangGraphDeprecatedSinceV05(DeprecationWarning):
    """Warning for features deprecated since LangGraph 0.5."""

    pass


class LangGraphDeprecatedSinceV10(DeprecationWarning):
    """Warning for features deprecated since LangGraph 1.0."""

    pass


class LangGraphDeprecatedSinceV11(DeprecationWarning):
    """Warning for features deprecated since LangGraph 1.1."""

    pass


__all__ = ["LangGraphDeprecatedSinceV05", "LangGraphDeprecatedSinceV10", "LangGraphDeprecatedSinceV11"]
