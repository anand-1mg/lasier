"""Redis cache adapter for circuit breaker.

This module provides an adapter for redis-py to work with the circuit breaker.
It handles the redis-specific implementation details, particularly the 'add'
operation which uses SET with NX flag in Redis.
"""
from lasier.types import Timeout

from .base import CacheAdapterBase


class Adapter(CacheAdapterBase):
    """Adapter for redis-py library.
    
    This adapter wraps a redis.Redis client to provide the interface
    required by the circuit breaker. It handles the redis-specific
    'add' operation using SET with the NX (not exists) flag.
    
    Example:
        >>> from redis import Redis
        >>> from lasier.adapters.caches import RedisAdapter
        >>> 
        >>> redis_client = Redis(host='localhost', port=6379, db=0)
        >>> adapter = RedisAdapter(redis_client)
    """
    def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add a key-value pair only if the key doesn't exist.
        
        Uses Redis SET command with NX flag to ensure atomic add operation.
        
        Args:
            key: The cache key
            value: The integer value to store
            timeout: Optional expiry timeout in seconds
        """
        self.cache.set(key, value, timeout, nx=True)
