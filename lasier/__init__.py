"""Lasier - A sync/async circuit breaker implementation.

Lasier provides a robust implementation of the Circuit Breaker pattern
for both synchronous and asynchronous Python code. The circuit breaker
pattern helps prevent cascading failures by detecting when a service
is failing and temporarily stopping requests to that service.

Main components:
- Circuit Breaker: Synchronous and asynchronous implementations
- Rules: Define when circuits open (MaxFailuresRule, PercentageFailuresRule)
- Adapters: Connect to various cache backends (Redis, Django, aiocache)

Example:
    >>> from lasier.circuit_breaker.sync import CircuitBreaker
    >>> from lasier.circuit_breaker.rules import MaxFailuresRule
    >>> from lasier.adapters.caches import RedisAdapter
    >>> from redis import Redis
    >>> 
    >>> rule = MaxFailuresRule(max_failures=5, failure_cache_key='my_service')
    >>> cache = RedisAdapter(Redis(host='localhost', port=6379))
    >>> 
    >>> with CircuitBreaker(rule=rule, cache=cache, failure_exception=Exception):
    ...     # Your protected code here
    ...     pass

For more information, see the README.md or visit:
https://github.com/luizalabs/lasier
"""

__version__ = '0.3.0'
