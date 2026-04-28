"""Redis cache implementation (stub)."""

from langgraph.cache.base import BaseCache, FullKey


class RedisCache(BaseCache):
    """Redis cache implementation."""

    def __init__(self, url: str = "redis://localhost:6379") -> None:
        self.url = url

    def get(self, key: FullKey):
        raise NotImplementedError

    def set(self, key: FullKey, value, ttl=None):
        raise NotImplementedError

    def delete(self, key: FullKey):
        raise NotImplementedError
