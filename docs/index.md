# Lasier Documentation

Welcome to the Lasier documentation! Lasier is a robust, production-ready implementation of the Circuit Breaker pattern for Python, supporting both synchronous and asynchronous code.

## What is a Circuit Breaker?

The Circuit Breaker pattern is a design pattern used in modern software development to detect failures and prevent the application from trying to perform an action that's likely to fail. It acts like an electrical circuit breaker that prevents electrical overload.

### Circuit States

A circuit breaker has three states:

1. **Closed** (Normal operation)
   - Requests pass through normally
   - Failures are counted
   - Circuit opens when failure threshold is reached

2. **Open** (Failing fast)
   - Requests fail immediately without attempting the operation
   - No load on the failing service
   - After timeout, transitions to half-open

3. **Half-Open** (Testing recovery)
   - Limited requests are allowed through
   - If successful, circuit closes
   - If failures continue, circuit reopens

## Why Use Lasier?

### Benefits

- **Prevent Cascading Failures**: Stop failures from propagating through your system
- **Fail Fast**: Return errors quickly instead of waiting for timeouts
- **Automatic Recovery**: Circuits automatically close when services recover
- **Resource Protection**: Prevent exhausting resources on failing services
- **Visibility**: Built-in logging for monitoring circuit state

### Use Cases

- **Microservices**: Protect service-to-service communication
- **External APIs**: Handle third-party API failures gracefully
- **Database Queries**: Protect against database overload
- **Batch Processing**: Handle failures in large-scale operations
- **Web Scraping**: Manage rate limits and connection failures

## Quick Start

### Installation

```bash
pip install lasier
```

### Basic Example

```python
from redis import Redis
from lasier.adapters.caches import RedisAdapter
from lasier.circuit_breaker.rules import MaxFailuresRule
from lasier.circuit_breaker.sync import CircuitBreaker

# Setup
redis_client = Redis(host='localhost', port=6379)
cache = RedisAdapter(redis_client)
rule = MaxFailuresRule(max_failures=5, failure_cache_key='my_service')

# Use as context manager
with CircuitBreaker(rule=rule, cache=cache, failure_exception=Exception):
    # Your protected code
    result = call_external_service()
```

## Documentation Structure

- **[API Reference](api-reference.md)**: Complete API documentation for all classes and methods
- **[Advanced Usage](advanced-usage.md)**: Advanced patterns, examples, and use cases
- **[Troubleshooting](troubleshooting.md)**: Common issues and their solutions
- **[Contributing](../CONTRIBUTING.md)**: Guidelines for contributing to Lasier

## Core Concepts

### Rules

Rules determine when a circuit should open:

- **MaxFailuresRule**: Opens after a fixed number of failures
- **PercentageFailuresRule**: Opens when failure percentage exceeds threshold

### Adapters

Adapters connect Lasier to cache backends:

- **RedisAdapter**: For redis-py
- **DjangoAdapter**: For Django cache
- **DjangoAsyncAdapter**: For Django async cache
- **AiocacheAdapter**: For aiocache

### Circuit Breakers

Two implementations available:

- **Synchronous**: `lasier.circuit_breaker.sync.CircuitBreaker`
- **Asynchronous**: `lasier.circuit_breaker.asyncio.CircuitBreaker`

## Next Steps

1. Read the [API Reference](api-reference.md) to understand all available options
2. Explore [Advanced Usage](advanced-usage.md) for real-world patterns
3. Check [Troubleshooting](troubleshooting.md) if you encounter issues
4. See [CONTRIBUTING.md](../CONTRIBUTING.md) to contribute

## Getting Help

- **GitHub Issues**: [https://github.com/luizalabs/lasier/issues](https://github.com/luizalabs/lasier/issues)
- **Stack Overflow**: Tag your questions with `lasier` and `circuit-breaker`
- **Discussions**: Use GitHub Discussions for general questions

## License

Lasier is released under the MIT License. See [LICENSE](../LICENSE) for details.
