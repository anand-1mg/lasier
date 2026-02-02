"""Base cache adapter classes for circuit breaker storage.

This module provides base adapter classes that wrap cache/storage backends
to provide a consistent interface for the circuit breaker. Separate classes
are provided for synchronous and asynchronous adapters.
"""
from typing import Any, Optional

from lasier.types import Timeout


class _CacheAdapterMixin:
    """Mixin providing common functionality for cache adapters.
    
    Provides initialization and value conversion utilities shared by
    both sync and async adapters.
    """
    def __init__(self, cache: Any) -> None:
        """Initialize the adapter with a cache backend.
        
        Args:
            cache: The underlying cache/storage backend
        """
        self.cache = cache

    def _convert_to_int(self, value: Optional[str]) -> Optional[int]:
        """Convert a cache value to integer.
        
        Args:
            value: The value to convert, typically a string from cache
            
        Returns:
            Integer value, or None if value is None
        """
        if value is not None:
            return int(value)
        return None


class CacheAdapterBase(_CacheAdapterMixin):
    """Synchronous cache adapter base class.
    
    Wraps a cache backend to provide the standard interface required by
    the synchronous circuit breaker. The underlying cache must implement
    methods: add, set, incr, get, expire, delete, flushdb.
    
    This adapter handles value conversion and delegates all operations
    to the underlying cache.
    
    Example:
        >>> from redis import Redis
        >>> redis_client = Redis(host='localhost', port=6379)
        >>> adapter = CacheAdapterBase(redis_client)
    """
    def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add a key-value pair only if the key doesn't exist.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        self.cache.add(key, value, timeout)

    def set(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Set a key-value pair, overwriting if it exists.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        self.cache.set(key, value, timeout)

    def incr(self, key: str) -> int:
        """Increment a key's value by 1.
        
        Args:
            key: The cache key to increment
            
        Returns:
            The new value after incrementing
        """
        return self.cache.incr(key)

    def get(self, key: str) -> Optional[int]:
        """Get a value from cache.
        
        Args:
            key: The cache key
            
        Returns:
            The integer value, or None if key doesn't exist
        """
        return self._convert_to_int(self.cache.get(key))

    def expire(self, key: str, timeout: Timeout) -> None:
        """Set an expiry timeout on a key.
        
        Args:
            key: The cache key
            timeout: Expiry timeout in seconds
        """
        self.cache.expire(key, timeout)

    def delete(self, key: str) -> None:
        """Delete a key from cache.
        
        Args:
            key: The cache key to delete
        """
        self.cache.delete(key)

    def flushdb(self) -> None:
        """Flush all keys from the database."""
        self.cache.flushdb()


class AsyncCacheAdapterBase(_CacheAdapterMixin):
    """Asynchronous cache adapter base class.
    
    Wraps an async cache backend to provide the standard interface required by
    the asynchronous circuit breaker. The underlying cache must implement
    async methods: add, set, incr, get, expire, delete, flushdb.
    
    This adapter handles value conversion and delegates all operations
    to the underlying async cache.
    
    Example:
        >>> from aiocache import Cache
        >>> cache = Cache(Cache.REDIS, endpoint='localhost', port=6379)
        >>> adapter = AsyncCacheAdapterBase(cache)
    """
    async def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add a key-value pair only if the key doesn't exist.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        await self.cache.add(key, value, timeout)

    async def set(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Set a key-value pair, overwriting if it exists.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        await self.cache.set(key, value, timeout)

    async def incr(self, key: str) -> int:
        """Increment a key's value by 1.
        
        Args:
            key: The cache key to increment
            
        Returns:
            The new value after incrementing
        """
        return await self.cache.incr(key)

    async def get(self, key: str) -> Optional[int]:
        """Get a value from cache.
        
        Args:
            key: The cache key
            
        Returns:
            The integer value, or None if key doesn't exist
        """
        return self._convert_to_int(await self.cache.get(key))

    async def expire(self, key: str, timeout: Timeout) -> None:
        """Set an expiry timeout on a key.
        
        Args:
            key: The cache key
            timeout: Expiry timeout in seconds
        """
        await self.cache.expire(key, timeout)

    async def delete(self, key: str) -> None:
        """Delete a key from cache.
        
        Args:
            key: The cache key to delete
        """
        await self.cache.delete(key)

    async def flushdb(self) -> None:
        """Flush all keys from the database."""
        await self.cache.flushdb()
