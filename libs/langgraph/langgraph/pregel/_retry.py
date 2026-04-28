"""Retry utilities for Pregel."""

from __future__ import annotations

from typing import Any, Optional, Sequence, Type


def _should_retry_on(
    exc: BaseException,
    retry_on: Optional[Sequence[Type[BaseException]]] = None,
) -> bool:
    """Check if an exception should trigger a retry."""
    if retry_on is None:
        return False
    return isinstance(exc, tuple(retry_on))


def _checkpoint_ns_for_parent_command(ns: str, parent_ns: Optional[str] = None) -> str:
    """Get checkpoint namespace for parent command."""
    if parent_ns:
        return f"{parent_ns}|{ns}"
    return ns


__all__ = [
    "_checkpoint_ns_for_parent_command",
    "_should_retry_on",
]
