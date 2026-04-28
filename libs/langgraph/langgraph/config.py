"""LangGraph config utilities."""

from __future__ import annotations

from typing import Any, Optional

from langgraph.types import StreamWriter


def get_stream_writer() -> Optional[StreamWriter]:
    """Get the current stream writer from context."""
    # This would typically use contextvars
    return None


__all__ = ["get_stream_writer"]
