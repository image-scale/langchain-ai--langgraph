"""Base cache classes."""

from __future__ import annotations

import abc
from typing import Any, NamedTuple, Optional, Tuple


class FullKey(NamedTuple):
    """Full cache key."""

    namespace: str
    key: str


class BaseCache(abc.ABC):
    """Base class for caches."""

    @abc.abstractmethod
    def get(self, key: FullKey) -> Optional[Any]:
        """Get a value from the cache."""
        ...

    @abc.abstractmethod
    def set(self, key: FullKey, value: Any, ttl: Optional[int] = None) -> None:
        """Set a value in the cache."""
        ...

    @abc.abstractmethod
    def delete(self, key: FullKey) -> None:
        """Delete a value from the cache."""
        ...

    async def aget(self, key: FullKey) -> Optional[Any]:
        """Get a value from the cache asynchronously."""
        return self.get(key)

    async def aset(self, key: FullKey, value: Any, ttl: Optional[int] = None) -> None:
        """Set a value in the cache asynchronously."""
        return self.set(key, value, ttl)

    async def adelete(self, key: FullKey) -> None:
        """Delete a value from the cache asynchronously."""
        return self.delete(key)
