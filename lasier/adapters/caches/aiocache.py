"""Aiocache adapter for circuit breaker.

This module provides an adapter for the aiocache library to work with
the asynchronous circuit breaker.
"""
from lasier.types import Timeout

from .base import AsyncCacheAdapterBase


class Adapter(AsyncCacheAdapterBase):
    """Adapter for aiocache library.
    
    This adapter wraps an aiocache Cache instance to provide the interface
    required by the async circuit breaker. It handles aiocache-specific
    method names and behaviors.
    
    Example:
        >>> from aiocache import Cache
        >>> from lasier.adapters.caches import AiocacheAdapter
        >>> 
        >>> cache = Cache(Cache.REDIS, endpoint='localhost', port=6379)
        >>> adapter = AiocacheAdapter(cache)
    """
    async def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add a key-value pair only if the key doesn't exist.
        
        Silently handles ValueError that aiocache raises when key exists.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        try:
            await super().add(key, value, timeout)
        except ValueError:
            return

    async def incr(self, key: str) -> int:
        """Increment a key's value by 1 using aiocache's increment method.
        
        Args:
            key: The cache key to increment
            
        Returns:
            The new value after incrementing
        """
        return await self.cache.increment(key)

    async def flushdb(self) -> None:
        """Flush all keys from the cache using aiocache's clear method."""
        await self.cache.clear()
