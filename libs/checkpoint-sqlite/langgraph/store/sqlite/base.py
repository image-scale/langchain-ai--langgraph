"""SQLite store base configuration."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class SqliteIndexConfig(TypedDict, total=False):
    """Configuration for SQLite indexing."""

    fields: List[str]
    embed: Optional[Any]
