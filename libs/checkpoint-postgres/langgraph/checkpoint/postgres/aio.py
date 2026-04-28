"""Async PostgreSQL checkpoint saver."""

from __future__ import annotations

from typing import Any, Optional

from langgraph.checkpoint.base import BaseCheckpointSaver


class AsyncPostgresSaver(BaseCheckpointSaver):
    """Async PostgreSQL checkpoint saver."""

    def __init__(self, conn_string: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self.conn_string = conn_string

    def get_tuple(self, config):
        raise NotImplementedError

    def list(self, config, *, filter=None, before=None, limit=None):
        raise NotImplementedError

    def put(self, config, checkpoint, metadata, new_versions):
        raise NotImplementedError


class AsyncShallowPostgresSaver(AsyncPostgresSaver):
    """Async shallow PostgreSQL checkpoint saver."""

    pass
