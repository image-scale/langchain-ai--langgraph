"""SDK caching utilities."""

from __future__ import annotations

import asyncio
from typing import Any, Callable, Optional, TypeVar

T = TypeVar("T")

# Module-level SWR API reference (may be None)
_api_swr: Optional[Any] = None


async def swr(
    key: str,
    fetcher: Callable[[], T],
    *,
    ttl: int = 60,
    stale_ttl: int = 300,
) -> T:
    """Stale-while-revalidate cache helper.

    Args:
        key: Cache key
        fetcher: Function to fetch fresh data
        ttl: Time-to-live in seconds for fresh data
        stale_ttl: Time-to-live in seconds for stale data

    Returns:
        Cached or fresh data
    """
    # Simple implementation - just call fetcher
    if asyncio.iscoroutinefunction(fetcher):
        return await fetcher()
    return fetcher()
