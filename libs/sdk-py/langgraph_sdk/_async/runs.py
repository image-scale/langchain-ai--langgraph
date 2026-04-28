"""Async runs utilities."""

from __future__ import annotations

from typing import Any, AsyncIterator, Dict


async def _wrap_stream_v2(stream: AsyncIterator[tuple[str, str]]) -> AsyncIterator[Dict[str, Any]]:
    """Wrap an SSE stream as v2 stream dicts."""
    from langgraph_sdk._shared.utilities import _sse_to_v2_dict

    async for event, data in stream:
        yield _sse_to_v2_dict(event, data)
