"""SQLite cache implementation (stub)."""

from langgraph.cache.base import BaseCache, FullKey


class SqliteCache(BaseCache):
    """SQLite cache implementation."""

    def __init__(self, path: str = ":memory:") -> None:
        self.path = path

    def get(self, key: FullKey):
        raise NotImplementedError

    def set(self, key: FullKey, value, ttl=None):
        raise NotImplementedError

    def delete(self, key: FullKey):
        raise NotImplementedError
