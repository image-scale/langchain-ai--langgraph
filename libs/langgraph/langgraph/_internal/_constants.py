"""Internal constants for LangGraph."""

from __future__ import annotations

# Configuration keys
CONFIG_KEY_NODE_FINISHED = "langgraph_node_finished"
CONFIG_KEY_SEND = "langgraph_send"
CONFIG_KEY_READ = "langgraph_read"
CONFIG_KEY_CHECKPOINT_NS = "langgraph_checkpoint_ns"
CONFIG_KEY_CHECKPOINT_ID = "langgraph_checkpoint_id"
CONFIG_KEY_STREAM = "langgraph_stream"
CONFIG_KEY_RESUMING = "langgraph_resuming"

# Task types
PULL = "pull"
PUSH = "push"
ERROR = "error"
INTERRUPT = "interrupt"

# Sentinel values
MISSING = object()

__all__ = [
    "CONFIG_KEY_CHECKPOINT_ID",
    "CONFIG_KEY_CHECKPOINT_NS",
    "CONFIG_KEY_NODE_FINISHED",
    "CONFIG_KEY_READ",
    "CONFIG_KEY_RESUMING",
    "CONFIG_KEY_SEND",
    "CONFIG_KEY_STREAM",
    "ERROR",
    "INTERRUPT",
    "MISSING",
    "PULL",
    "PUSH",
]
