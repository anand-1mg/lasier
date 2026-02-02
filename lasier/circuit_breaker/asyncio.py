"""Asynchronous Circuit Breaker implementation.

This module provides an asynchronous implementation of the Circuit Breaker pattern.
It can be used as an async context manager or as a decorator to protect async functions
from repeated failures.

Example:
    As an async context manager:
    
        async with CircuitBreaker(rule=rule, cache=cache, failure_exception=MyError):
            # Your protected async code here
            await some_async_function()
    
    As a decorator:
    
        @circuit_breaker(rule=rule, cache=cache, failure_exception=MyError)
        async def my_async_function():
            # Your protected async code here
            await some_async_function()
"""
import asyncio
from functools import wraps

from lasier.types import Timeout

from .base import CircuitBreakerBase


class CircuitBreaker(CircuitBreakerBase):
    """Asynchronous Circuit Breaker implementation.
    
    This class implements the Circuit Breaker pattern for asynchronous code.
    It can be used as an async context manager (async with statement) or as a decorator.
    
    The circuit breaker monitors failures and automatically "opens" when
    failures exceed the configured threshold, preventing further execution
    until the circuit timeout expires.
    """
    async def is_circuit_open(self) -> bool:
        """Check if the circuit is currently open.
        
        Returns:
            True if the circuit is open, False otherwise
        """
        return await self.cache.get(self.circuit_cache_key) or False

    async def get_total_failures(self) -> int:
        """Get the current count of failures.
        
        Returns:
            The number of failures recorded, or 0 if none
        """
        return await self.cache.get(self.rule.failure_cache_key) or 0

    async def get_total_requests(self) -> int:
        """Get the current count of requests.
        
        Returns:
            The number of requests recorded, or 0 if none or not tracked
        """
        if not self.rule.request_cache_key:
            return 0

        return await self.cache.get(self.rule.request_cache_key) or 0

    async def open_circuit(self) -> None:
        """Open the circuit breaker.
        
        Sets the circuit state to open, preventing further execution until
        the circuit timeout expires. Also clears failure and request counts.
        Uses asyncio.gather for concurrent deletion when request tracking is enabled.
        """
        await self.cache.set(self.circuit_cache_key, 1, self.circuit_timeout)

        # Delete the cache key to mitigate multiple sequentials openings
        # when a key is created accidentally without timeout (from an incr
        # operation)

        if self.rule.request_cache_key is not None:
            await asyncio.gather(
                self.cache.delete(self.rule.failure_cache_key),
                self.cache.delete(self.rule.request_cache_key),
            )

        else:
            await self.cache.delete(self.rule.failure_cache_key)

        self._notify_open_circuit()

    async def __aenter__(self):
        """Enter the async circuit breaker context.
        
        Raises:
            failure_exception: If the circuit is already open
            
        Returns:
            self: The circuit breaker instance
        """
        if await self.is_circuit_open():
            raise self.failure_exception

        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        """Exit the async circuit breaker context.
        
        Increments request count and handles any caught exceptions by
        incrementing failure count and potentially opening the circuit.
        Uses asyncio.gather for concurrent operations where possible.
        
        Args:
            exc_type: The type of exception that occurred, if any
            exc_value: The exception instance that occurred, if any
            traceback: The traceback object, if any
            
        Raises:
            failure_exception: If the circuit opens due to max failures
        """
        await self._increase_request_count()
        if self._is_catchable_exception(exc_type):
            await self._increase_failure_count()

            total_failures, total_requests = await asyncio.gather(
                self.get_total_failures(), self.get_total_requests()
            )

            if self.rule.should_open_circuit(
                total_failures=total_failures, total_requests=total_requests
            ):
                await self.open_circuit()
                self._notify_max_failures_exceeded()
                raise self.failure_exception

    def __call__(self, func):
        """Use circuit breaker as a decorator for async functions.
        
        Args:
            func: The async function to wrap with circuit breaker protection
            
        Returns:
            Wrapped async function that uses the circuit breaker
        """
        @wraps(func)
        async def inner(*args, **kwargs):
            async with self:
                return await func(*args, **kwargs)

        return inner

    async def _increase_failure_count(self) -> None:
        """Increment the failure counter in cache.
        
        Only increments if the circuit is not already open and the rule
        allows failure count increases. Uses asyncio.gather for concurrent
        operations.
        """
        if (
            await self.is_circuit_open()
            or not self.rule.should_increase_failure_count()
        ):
            return

        total_failures, total_requests = await asyncio.gather(
            self._incr(self.rule.failure_cache_key, self.failure_timeout),
            self.get_total_requests(),
        )

        self.rule.log_increase_failures(
            total_failures=total_failures, total_requests=total_requests
        )

    async def _increase_request_count(self) -> None:
        """Increment the request counter in cache.
        
        Only increments if the circuit is not already open and the rule
        allows request count increases. Also ensures the failure cache key
        exists with the same timeout for accurate percentage calculations.
        """
        if (
            await self.is_circuit_open()
            or not self.rule.should_increase_request_count()
        ):
            return

        await self._incr(
            self.rule.request_cache_key, self.failure_timeout  # type: ignore
        )
        # To calculate the exact percentage, the cache of requests and the
        # cache of failures must expire at the same time.
        if self.rule.should_increase_failure_count():
            await self.cache.add(
                self.rule.failure_cache_key, 0, self.failure_timeout
            )

    async def _incr(self, key: str, timeout: Timeout) -> int:
        """Increment a cache key and set expiry on first increment.
        
        Args:
            key: The cache key to increment
            timeout: The expiry timeout to set on first increment
            
        Returns:
            The new value after incrementing
        """
        value = await self.cache.incr(key)
        if value == 1:
            await self.cache.expire(key, timeout)
        return value


circuit_breaker = CircuitBreaker
