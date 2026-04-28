"""In-memory cache implementation."""

from __future__ import annotations

import threading
import time
from typing import Any, Optional

from langgraph.cache.base import BaseCache, FullKey


class InMemoryCache(BaseCache):
    """In-memory cache implementation."""

    def __init__(self) -> None:
        self._data: dict[FullKey, tuple[Any, Optional[float]]] = {}
        self._lock = threading.Lock()

    def get(self, key: FullKey) -> Optional[Any]:
        """Get a value from the cache."""
        with self._lock:
            if key in self._data:
                value, expires_at = self._data[key]
                if expires_at is None or expires_at > time.time():
                    return value
                # Expired
                del self._data[key]
            return None

    def set(self, key: FullKey, value: Any, ttl: Optional[int] = None) -> None:
        """Set a value in the cache."""
        expires_at = None
        if ttl is not None:
            expires_at = time.time() + ttl

        with self._lock:
            self._data[key] = (value, expires_at)

    def delete(self, key: FullKey) -> None:
        """Delete a value from the cache."""
        with self._lock:
            self._data.pop(key, None)
