"""Sync runs utilities."""

from __future__ import annotations

from typing import Any, Dict, Iterator


def _wrap_stream_v2_sync(stream: Iterator[tuple[str, str]]) -> Iterator[Dict[str, Any]]:
    """Wrap an SSE stream as v2 stream dicts."""
    from langgraph_sdk._shared.utilities import _sse_to_v2_dict

    for event, data in stream:
        yield _sse_to_v2_dict(event, data)
