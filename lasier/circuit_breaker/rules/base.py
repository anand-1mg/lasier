"""Base classes for Circuit Breaker rules.

Rules determine when a circuit breaker should open or close based on
failure counts, request counts, and other metrics. This module provides
the abstract base class that all rules must implement.
"""
import abc
from typing import Optional


class BaseRule(metaclass=abc.ABCMeta):
    """Abstract base class for circuit breaker rules.
    
    Rules encapsulate the logic for determining when a circuit should open
    based on failure and request metrics. All concrete rule implementations
    must inherit from this class and implement the abstract methods.
    
    Attributes:
        failure_cache_key: Cache key for storing failure count
        request_cache_key: Optional cache key for storing request count
    """
    def __init__(
        self, failure_cache_key: str, request_cache_key: Optional[str] = None
    ) -> None:
        """Initialize the rule.
        
        Args:
            failure_cache_key: Cache key for storing failure count
            request_cache_key: Optional cache key for storing request count.
                             Required for percentage-based rules.
        """
        self.failure_cache_key = failure_cache_key
        self.request_cache_key = request_cache_key

    @abc.abstractmethod
    def should_open_circuit(
        self, total_failures: int, total_requests: int
    ) -> bool:
        """Determine if the circuit should open based on current metrics.
        
        Args:
            total_failures: Current count of failures
            total_requests: Current count of requests
            
        Returns:
            True if the circuit should open, False otherwise
        """
        pass

    def should_increase_failure_count(self) -> bool:
        """Determine if failure count should be incremented.
        
        Returns:
            True if failure_cache_key is configured, False otherwise
        """
        return self.failure_cache_key is not None

    def should_increase_request_count(self) -> bool:
        """Determine if request count should be incremented.
        
        Returns:
            True if request_cache_key is configured, False otherwise
        """
        return self.request_cache_key is not None

    @abc.abstractmethod
    def log_increase_failures(
        self, total_failures: int, total_requests: int
    ) -> None:
        """Log information when failure count is incremented.
        
        Args:
            total_failures: Current count of failures after increment
            total_requests: Current count of requests
        """
        pass
