"""Async SQLite store implementation."""

from __future__ import annotations

from typing import Any, Iterable, Optional

from langgraph.store.base import BaseStore, Op, Result


class AsyncSqliteStore(BaseStore):
    """Async SQLite store implementation."""

    def __init__(self, conn_string: str = ":memory:", **kwargs) -> None:
        self.conn_string = conn_string

    def batch(self, ops: Iterable[Op]) -> list[Result]:
        raise NotImplementedError
