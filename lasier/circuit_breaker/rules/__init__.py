"""Rules for circuit breaker behavior.

This module exports rules that determine when a circuit breaker should open:

- BaseRule: Abstract base class for all rules
- MaxFailuresRule: Opens circuit after a fixed number of failures
- PercentageFailuresRule: Opens circuit when failure percentage exceeds threshold

Example:
    >>> from lasier.circuit_breaker.rules import MaxFailuresRule
    >>> rule = MaxFailuresRule(max_failures=5, failure_cache_key='my_service')
    
    >>> from lasier.circuit_breaker.rules import PercentageFailuresRule
    >>> rule = PercentageFailuresRule(
    ...     max_failures_percentage=50,
    ...     failure_cache_key='my_service_failures',
    ...     min_accepted_requests=100,
    ...     request_cache_key='my_service_requests'
    ... )
"""
from .base import BaseRule  # noqa
from .max_failures import MaxFailuresRule  # noqa
from .percentage_failures import PercentageFailuresRule  # noqa

