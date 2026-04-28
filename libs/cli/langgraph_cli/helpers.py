"""CLI helpers for formatting log output."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional


def format_timestamp(ts: str) -> str:
    """Format a timestamp string for display."""
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, AttributeError):
        return str(ts)


def level_fg(level: str) -> str:
    """Get the foreground color for a log level."""
    level = level.upper()
    colors = {
        "DEBUG": "blue",
        "INFO": "green",
        "WARNING": "yellow",
        "WARN": "yellow",
        "ERROR": "red",
        "CRITICAL": "red",
        "FATAL": "red",
    }
    return colors.get(level, "white")


def format_log_entry(entry: Dict[str, Any]) -> str:
    """Format a log entry for display."""
    timestamp = entry.get("timestamp", "")
    level = entry.get("level", "INFO")
    message = entry.get("message", "")

    formatted_ts = format_timestamp(timestamp) if timestamp else ""

    # Build output line
    parts = []
    if formatted_ts:
        parts.append(f"[{formatted_ts}]")
    parts.append(f"[{level.upper():8s}]")
    parts.append(message)

    return " ".join(parts)
