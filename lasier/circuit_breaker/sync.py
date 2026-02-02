"""Synchronous Circuit Breaker implementation.

This module provides a synchronous implementation of the Circuit Breaker pattern.
It can be used as a context manager or as a decorator to protect synchronous functions
from repeated failures.

Example:
    As a context manager:
    
        with CircuitBreaker(rule=rule, cache=cache, failure_exception=MyError):
            # Your protected code here
            pass
    
    As a decorator:
    
        @circuit_breaker(rule=rule, cache=cache, failure_exception=MyError)
        def my_function():
            # Your protected code here
            pass
"""
from functools import wraps

from lasier.adapters.caches.base import CacheAdapterBase
from lasier.types import Timeout

from .base import CircuitBreakerBase


class CircuitBreaker(CircuitBreakerBase):
    """Synchronous Circuit Breaker implementation.
    
    This class implements the Circuit Breaker pattern for synchronous code.
    It can be used as a context manager (with statement) or as a decorator.
    
    The circuit breaker monitors failures and automatically "opens" when
    failures exceed the configured threshold, preventing further execution
    until the circuit timeout expires.
    """
    def __init__(self, *args, **kwargs) -> None:
        """Initialize the synchronous circuit breaker.
        
        Wraps the cache with CacheAdapterBase if needed to ensure
        consistent interface.
        
        Args:
            *args: Positional arguments passed to CircuitBreakerBase
            **kwargs: Keyword arguments passed to CircuitBreakerBase
        """
        super().__init__(*args, **kwargs)
        if not isinstance(self.cache, CacheAdapterBase):
            self.cache = CacheAdapterBase(self.cache)

    def is_circuit_open(self) -> bool:
        """Check if the circuit is currently open.
        
        Returns:
            True if the circuit is open, False otherwise
        """
        return self.cache.get(self.circuit_cache_key) == 1

    def get_total_failures(self) -> int:
        """Get the current count of failures.
        
        Returns:
            The number of failures recorded, or 0 if none
        """
        return self.cache.get(self.rule.failure_cache_key) or 0

    def get_total_requests(self) -> int:
        """Get the current count of requests.
        
        Returns:
            The number of requests recorded, or 0 if none or not tracked
        """
        if self.rule.request_cache_key is None:
            return 0

        return self.cache.get(self.rule.request_cache_key) or 0

    def open_circuit(self) -> None:
        """Open the circuit breaker.
        
        Sets the circuit state to open, preventing further execution until
        the circuit timeout expires. Also clears failure and request counts.
        """
        self.cache.set(self.circuit_cache_key, 1, self.circuit_timeout)

        # Delete the cache key to mitigate multiple sequentials openings
        # when a key is created accidentally without timeout (from an incr
        # operation)
        self.cache.delete(self.rule.failure_cache_key)

        if self.rule.request_cache_key is not None:
            self.cache.delete(self.rule.request_cache_key)

        self._notify_open_circuit()

    def __enter__(self):
        """Enter the circuit breaker context.
        
        Raises:
            failure_exception: If the circuit is already open
            
        Returns:
            self: The circuit breaker instance
        """
        if self.is_circuit_open():
            raise self.failure_exception

        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Exit the circuit breaker context.
        
        Increments request count and handles any caught exceptions by
        incrementing failure count and potentially opening the circuit.
        
        Args:
            exc_type: The type of exception that occurred, if any
            exc_value: The exception instance that occurred, if any
            traceback: The traceback object, if any
            
        Raises:
            failure_exception: If the circuit opens due to max failures
        """
        self._increase_request_count()
        if self._is_catchable_exception(exc_type):
            self._increase_failure_count()

            if self.rule.should_open_circuit(
                total_failures=self.get_total_failures(),
                total_requests=self.get_total_requests(),
            ):
                self.open_circuit()
                self._notify_max_failures_exceeded()
                raise self.failure_exception

    def __call__(self, func):
        """Use circuit breaker as a decorator.
        
        Args:
            func: The function to wrap with circuit breaker protection
            
        Returns:
            Wrapped function that uses the circuit breaker
        """
        @wraps(func)
        def inner(*args, **kwargs):
            with self:
                return func(*args, **kwargs)

        return inner

    def _increase_failure_count(self) -> None:
        """Increment the failure counter in cache.
        
        Only increments if the circuit is not already open and the rule
        allows failure count increases.
        """
        if (
            self.is_circuit_open()
            or not self.rule.should_increase_failure_count()
        ):
            return

        total_failures = self._incr(
            self.rule.failure_cache_key, self.failure_timeout
        )

        self.rule.log_increase_failures(
            total_failures=total_failures,
            total_requests=self.get_total_requests(),
        )

    def _increase_request_count(self) -> None:
        """Increment the request counter in cache.
        
        Only increments if the circuit is not already open and the rule
        allows request count increases. Also ensures the failure cache key
        exists with the same timeout for accurate percentage calculations.
        """
        if (
            self.is_circuit_open()
            or not self.rule.should_increase_request_count()
        ):
            return

        self._incr(
            self.rule.request_cache_key, self.failure_timeout  # type: ignore
        )
        # To calculate the exact percentage, the cache of requests and the
        # cache of failures must expire at the same time.
        if self.rule.should_increase_failure_count():
            self.cache.add(
                self.rule.failure_cache_key, 0, self.failure_timeout
            )

    def _incr(self, key: str, timeout: Timeout) -> int:
        """Increment a cache key and set expiry on first increment.
        
        Args:
            key: The cache key to increment
            timeout: The expiry timeout to set on first increment
            
        Returns:
            The new value after incrementing
        """
        value = self.cache.incr(key)
        if value == 1:
            self.cache.expire(key, timeout)
        return value


circuit_breaker = CircuitBreaker
