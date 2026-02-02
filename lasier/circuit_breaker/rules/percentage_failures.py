"""Percentage failures rule for circuit breaker.

This module provides a rule that opens the circuit when the percentage of
failures exceeds a specified threshold, with a minimum request count requirement.
"""
import logging

from .base import BaseRule

logger = logging.getLogger(__name__)


class PercentageFailuresRule(BaseRule):
    """Rule to open circuit based on percentage of failures.
    
    This rule opens the circuit when the percentage of failures exceeds the
    configured threshold, but only after a minimum number of requests have
    been made. This prevents the circuit from opening too quickly when there's
    insufficient data.
    
    Attributes:
        max_failures_percentage: Maximum percentage of failures (0-100)
        failure_cache_key: Cache key for storing failure count
        min_accepted_requests: Minimum requests before percentage is calculated
        request_cache_key: Cache key for storing request count
        
    Example:
        >>> rule = PercentageFailuresRule(
        ...     max_failures_percentage=50,
        ...     failure_cache_key='my_service_failures',
        ...     min_accepted_requests=100,
        ...     request_cache_key='my_service_requests'
        ... )
        >>> # Circuit opens if >50% failures after 100+ requests
    """
    def __init__(
        self,
        max_failures_percentage: int,
        failure_cache_key: str,
        min_accepted_requests: int,
        request_cache_key: str,
    ) -> None:
        """Initialize the PercentageFailuresRule.
        
        Args:
            max_failures_percentage: Maximum percentage of failures (0-100)
            failure_cache_key: Cache key for storing failure count
            min_accepted_requests: Minimum requests before percentage is evaluated
            request_cache_key: Cache key for storing request count
        """
        super().__init__(
            failure_cache_key=failure_cache_key,
            request_cache_key=request_cache_key,
        )
        self.max_failures_percentage = max_failures_percentage
        self.min_accepted_requests = min_accepted_requests

    def _get_percentage_failures(
        self, total_failures: int, total_requests: int
    ) -> float:
        """Calculate the percentage of failures.
        
        Args:
            total_failures: Total number of failures
            total_requests: Total number of requests
            
        Returns:
            Percentage of failures (0-100), or 0 if no requests
        """
        if total_requests > 0:
            return (total_failures * 100) / total_requests
        return 0

    def should_open_circuit(
        self, total_failures: int, total_requests: int
    ) -> bool:
        """Determine if circuit should open based on failure percentage.
        
        The circuit opens only if both conditions are met:
        1. Total requests exceed min_accepted_requests
        2. Failure percentage >= max_failures_percentage
        
        Args:
            total_failures: Current count of failures
            total_requests: Current count of requests
            
        Returns:
            True if circuit should open, False otherwise
        """
        percentage_failures = self._get_percentage_failures(
            total_failures=total_failures, total_requests=total_requests
        )
        return (
            total_requests > self.min_accepted_requests
            and percentage_failures >= self.max_failures_percentage
        )

    def log_increase_failures(
        self, total_failures: int, total_requests: int
    ) -> None:
        """Log information when failure count increases.
        
        Args:
            total_failures: Current count of failures
            total_requests: Current count of requests
        """
        percentage_failures = self._get_percentage_failures(
            total_failures=total_failures, total_requests=total_requests
        )
        logger.info(
            f'Increase failure for: {self.failure_cache_key} - '
            f'max failures {self.max_failures_percentage}% - '
            f'total failures {total_failures} - '
            f'min accepted requests {self.min_accepted_requests} - '
            f'total requests {total_requests} - '
            f'percentage failures {percentage_failures}%'
        )
