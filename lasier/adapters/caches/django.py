"""Django cache adapter for circuit breaker.

This module provides adapters for Django's cache framework to work with
the circuit breaker. Both synchronous and asynchronous adapters are provided
to work with Django's sync and async cache backends.
"""
from typing import Optional

from lasier.types import Timeout

from .base import AsyncCacheAdapterBase, CacheAdapterBase


class Adapter(CacheAdapterBase):
    """Adapter for Django's synchronous cache framework.
    
    This adapter wraps Django's cache backend to provide the interface
    required by the circuit breaker. It handles Django-specific method
    names and behaviors.
    
    Example:
        >>> from django.core.cache import cache
        >>> from lasier.adapters.caches import DjangoAdapter
        >>> 
        >>> adapter = DjangoAdapter(cache)
    """
    def expire(self, key: str, timeout: Timeout = None) -> None:
        """Set an expiry timeout on a key using Django's touch method.
        
        Args:
            key: The cache key
            timeout: Expiry timeout in seconds
        """
        self.cache.touch(key, timeout)

    def incr(self, key: str) -> int:
        """Increment a key's value by 1.
        
        Handles Django's ValueError when key doesn't exist by creating it.
        
        Args:
            key: The cache key to increment
            
        Returns:
            The new value after incrementing
        """
        try:
            return self.cache.incr(key)
        except ValueError:
            self.cache.add(key, 1)
            return 1

    def flushdb(self) -> None:
        """Flush all keys from the cache using Django's clear method."""
        self.cache.clear()


class AdapterAsync(AsyncCacheAdapterBase):
    """Adapter for Django's asynchronous cache framework.
    
    This adapter wraps Django's async cache backend to provide the interface
    required by the async circuit breaker. It uses Django's async cache methods
    (aadd, aset, aincr, etc.).
    
    Available since Django 4.1+
    
    Example:
        >>> from django.core.cache import cache
        >>> from lasier.adapters.caches import DjangoAsyncAdapter
        >>> 
        >>> adapter = DjangoAsyncAdapter(cache)
    """
    async def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add a key-value pair only if the key doesn't exist.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        await self.cache.aadd(key, value, timeout)

    async def set(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Set a key-value pair, overwriting if it exists.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        await self.cache.aset(key, value, timeout)

    async def incr(self, key: str) -> int:
        """Increment a key's value by 1.
        
        Handles Django's ValueError when key doesn't exist by creating it.
        
        Args:
            key: The cache key to increment
            
        Returns:
            The new value after incrementing
        """
        try:
            return await self.cache.aincr(key)
        except ValueError:
            await self.cache.aadd(key, 1)
            return 1

    async def get(self, key: str) -> Optional[int]:
        """Get a value from cache.
        
        Args:
            key: The cache key
            
        Returns:
            The integer value, or None if key doesn't exist
        """
        return self._convert_to_int(await self.cache.aget(key))

    async def expire(self, key: str, timeout: Timeout) -> None:
        """Set an expiry timeout on a key using Django's atouch method.
        
        Args:
            key: The cache key
            timeout: Expiry timeout in seconds
        """
        await self.cache.atouch(key, timeout)

    async def delete(self, key: str) -> None:
        """Delete a key from cache.
        
        Args:
            key: The cache key to delete
        """
        await self.cache.adelete(key)

    async def flushdb(self) -> None:
        """Flush all keys from the cache using Django's aclear method."""
        await self.cache.aclear()
