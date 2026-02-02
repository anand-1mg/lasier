"""Base implementation for Circuit Breaker pattern.

This module provides the foundational classes for implementing the Circuit Breaker
pattern in both synchronous and asynchronous contexts. The Circuit Breaker pattern
prevents an application from repeatedly trying to execute an operation that's likely
to fail, allowing it to continue without waiting for the fault to be fixed or wasting
CPU cycles while it determines that the fault is long-lasting.
"""
import inspect
import logging
from typing import Any, Iterable, Optional, Type

from lasier.types import Timeout

from .rules.base import BaseRule

logger = logging.getLogger(__name__)
_ONE_MINUTE = 60


class CircuitBreakerBase:
    """Base class for Circuit Breaker implementations.
    
    This class provides the core functionality for circuit breaker behavior,
    including failure tracking, circuit state management, and exception handling.
    It's designed to be extended by both synchronous and asynchronous implementations.
    
    Attributes:
        rule: The rule that determines when to open/close the circuit
        cache: Storage backend for maintaining circuit state
        failure_timeout: Time window for counting failures (in seconds)
        circuit_timeout: Duration the circuit stays open (in seconds)
        circuit_cache_key: Cache key for storing circuit open/closed state
        failure_exception: Exception to raise when circuit opens or max failures exceeded
        catch_exceptions: Tuple of exceptions that count as failures
    """
    def __init__(
        self,
        rule: BaseRule,
        cache: Any,
        failure_exception: Type[Exception],
        failure_timeout: Timeout = _ONE_MINUTE,
        circuit_timeout: Timeout = _ONE_MINUTE,
        catch_exceptions: Optional[Iterable[Type[Exception]]] = None,
    ) -> None:
        """Initialize the Circuit Breaker.
        
        Args:
            rule: Rule instance that determines when to open/close the circuit
            cache: Cache/storage backend for maintaining circuit state
            failure_exception: Exception type to raise when circuit opens
            failure_timeout: Time window for counting failures in seconds (default: 60)
            circuit_timeout: Duration the circuit stays open in seconds (default: 60)
            catch_exceptions: Iterable of exception types to catch and count as failures.
                            If None, catches all exceptions (default: None)
        """
        self.rule = rule
        self.cache = cache
        self.failure_timeout = failure_timeout
        self.circuit_timeout = circuit_timeout
        self.circuit_cache_key = 'circuit_{}'.format(rule.failure_cache_key)
        self.failure_exception = failure_exception
        self.catch_exceptions = catch_exceptions or (Exception,)

    def _is_catchable_exception(self, exception: Type[Exception]) -> bool:
        """Check if an exception should be caught and counted as a failure.
        
        Args:
            exception: The exception type to check
            
        Returns:
            True if the exception should be caught, False otherwise
        """
        return inspect.isclass(exception) and any(
            issubclass(exception, exception_class)
            for exception_class in self.catch_exceptions
        )

    def _notify_open_circuit(self) -> None:
        """Log a critical message when the circuit is opened."""
        logger.critical(
            f'Open circuit for {self.rule.failure_cache_key} '
            f'{self.circuit_cache_key}'
        )

    def _notify_max_failures_exceeded(self) -> None:
        """Log an info message when maximum failures are exceeded."""
        logger.info(f'Max failures exceeded by: {self.rule.failure_cache_key}')
