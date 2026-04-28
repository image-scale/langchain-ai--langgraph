"""SQLite store implementation."""

from __future__ import annotations

from typing import Any, Iterable, Optional

from langgraph.store.base import BaseStore, Op, Result
from langgraph.store.sqlite.aio import AsyncSqliteStore
from langgraph.store.sqlite.base import SqliteIndexConfig


class SqliteStore(BaseStore):
    """SQLite store implementation."""

    def __init__(self, conn_string: str = ":memory:", **kwargs) -> None:
        self.conn_string = conn_string

    def batch(self, ops: Iterable[Op]) -> list[Result]:
        raise NotImplementedError


__all__ = [
    "AsyncSqliteStore",
    "SqliteIndexConfig",
    "SqliteStore",
]
