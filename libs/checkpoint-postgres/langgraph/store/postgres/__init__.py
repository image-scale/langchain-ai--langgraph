"""PostgreSQL store implementation."""

from __future__ import annotations

from typing import Any, Iterable, Optional

from langgraph.store.base import BaseStore, Op, Result


class PostgresStore(BaseStore):
    """PostgreSQL store implementation."""

    def __init__(self, conn_string: str, **kwargs) -> None:
        self.conn_string = conn_string

    def batch(self, ops: Iterable[Op]) -> list[Result]:
        raise NotImplementedError


class AsyncPostgresStore(BaseStore):
    """Async PostgreSQL store implementation."""

    def __init__(self, conn_string: str, **kwargs) -> None:
        self.conn_string = conn_string

    def batch(self, ops: Iterable[Op]) -> list[Result]:
        raise NotImplementedError
