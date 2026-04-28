"""Shared utility functions."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple


def _sse_to_v2_dict(event: str, data: str) -> Dict[str, Any]:
    """Convert an SSE event to a v2 stream dict."""
    try:
        parsed_data = json.loads(data)
    except json.JSONDecodeError:
        parsed_data = data

    result: Dict[str, Any] = {}

    if event == "values":
        result["values"] = parsed_data
    elif event == "updates":
        result["updates"] = parsed_data
    elif event == "custom":
        result["data"] = parsed_data
    elif event == "checkpoint":
        result["checkpoint"] = parsed_data
    elif event == "tasks":
        result["tasks"] = parsed_data
    elif event == "debug":
        result["debug"] = parsed_data
    elif event == "metadata":
        result["metadata"] = parsed_data
    else:
        result["event"] = event
        result["data"] = parsed_data

    return result
