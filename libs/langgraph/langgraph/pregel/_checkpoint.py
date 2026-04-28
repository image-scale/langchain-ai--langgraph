"""Checkpoint utilities for Pregel."""

from __future__ import annotations

from typing import Any, Dict, Optional

from langgraph.checkpoint.base import Checkpoint


def empty_checkpoint() -> Checkpoint:
    """Create an empty checkpoint."""
    import uuid
    from datetime import datetime, timezone

    return Checkpoint(
        v=1,
        id=str(uuid.uuid4()),
        ts=datetime.now(timezone.utc).isoformat(),
        channel_values={},
        channel_versions={},
        versions_seen={},
        pending_sends=[],
    )


def copy_checkpoint(checkpoint: Checkpoint) -> Checkpoint:
    """Copy a checkpoint."""
    return Checkpoint(
        v=checkpoint.get("v", 1),
        id=checkpoint.get("id", ""),
        ts=checkpoint.get("ts", ""),
        channel_values=checkpoint.get("channel_values", {}).copy(),
        channel_versions=checkpoint.get("channel_versions", {}).copy(),
        versions_seen={
            k: v.copy() for k, v in checkpoint.get("versions_seen", {}).items()
        },
        pending_sends=checkpoint.get("pending_sends", []).copy(),
    )


def channels_from_checkpoint(checkpoint: Optional[Checkpoint]) -> Dict[str, Any]:
    """Extract channel values from a checkpoint."""
    if checkpoint is None:
        return {}
    return checkpoint.get("channel_values", {})


__all__ = [
    "channels_from_checkpoint",
    "copy_checkpoint",
    "empty_checkpoint",
]
