"""Maximum failures rule for circuit breaker.

This module provides a rule that opens the circuit when the number of
failures reaches a specified threshold.
"""
import logging

from .base import BaseRule

logger = logging.getLogger(__name__)


class MaxFailuresRule(BaseRule):
    """Rule to open circuit based on maximum number of failures.
    
    This rule opens the circuit when the total number of failures reaches
    or exceeds the configured maximum. It's the simplest rule and doesn't
    consider the number of requests, only the absolute failure count.
    
    Attributes:
        max_failures: Maximum number of failures before opening circuit
        failure_cache_key: Cache key for storing failure count
        
    Example:
        >>> rule = MaxFailuresRule(max_failures=5, failure_cache_key='my_service')
        >>> # Circuit will open after 5 failures
    """
    def __init__(self, max_failures: int, failure_cache_key: str) -> None:
        """Initialize the MaxFailuresRule.
        
        Args:
            max_failures: Maximum number of failures before opening circuit
            failure_cache_key: Cache key for storing failure count
        """
        super().__init__(failure_cache_key=failure_cache_key)
        self.max_failures = max_failures

    def should_open_circuit(
        self, total_failures: int, total_requests: int
    ) -> bool:
        """Determine if circuit should open based on failure count.
        
        Args:
            total_failures: Current count of failures
            total_requests: Current count of requests (not used in this rule)
            
        Returns:
            True if total_failures >= max_failures, False otherwise
        """
        return total_failures >= self.max_failures

    def log_increase_failures(
        self, total_failures: int, total_requests: int
    ) -> None:
        """Log information when failure count increases.
        
        Args:
            total_failures: Current count of failures
            total_requests: Current count of requests
        """
        logger.info(
            f'Increase failure for: {self.failure_cache_key} - '
            f'max failures {self.max_failures} - '
            f'total requests {total_requests} - '
            f'total failures {total_failures}'
        )
