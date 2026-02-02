# Lasier

[![Build Status](https://github.com/luizalabs/lasier/actions/workflows/main.yaml/badge.svg)](https://github.com/luizalabs/lasier/actions)
[![PyPI version](https://badge.fury.io/py/lasier.svg)](https://badge.fury.io/py/lasier)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A robust, production-ready sync/async circuit breaker implementation for Python.

## Overview

Lasier provides a flexible implementation of the Circuit Breaker pattern, a critical design pattern for building resilient distributed systems. It helps prevent cascading failures by detecting when a service is failing and temporarily stopping requests to that service, allowing it to recover.

According to Nygard in his masterpiece book [Release It!](http://pragprog.com/titles/mnee/release-it):

> [...] circuit breakers protect overeager gadget hounds from burning their houses down. The principle is the same: detect excess usage, fail first, and open the circuit. More abstractly, the circuit breaker exists to allow one subsystem (an electrical circuit) to fail (excessive current draw, possibly from a short circuit) without destroying the entire system (the house). Furthermore, once the danger has passed, the circuit breaker can be reset to restore full function to the system.

### Key Features

- 🔄 **Sync & Async Support**: Works seamlessly with both synchronous and asynchronous code
- 📊 **Flexible Rules**: Built-in rules for max failures and percentage-based thresholds
- 🔌 **Multiple Backends**: Adapters for Redis, Django Cache, and aiocache
- 🎯 **Easy Integration**: Use as context manager or decorator
- 🛡️ **Production Ready**: Battle-tested in production environments
- 📝 **Fully Typed**: Complete type hints for better IDE support

## Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
  - [Rules](#rule)
  - [Circuit Breaker](#circuit-breaker)
  - [Circuit State Storage](#circuit-state-storage)
  - [Adapters](#adapters)
- [Advanced Examples](#advanced-examples)
- [Best Practices](#best-practices)
- [Contributing](#contributing)
- [License](#license)

## Requirements

- Python >= 3.8
- Optional: redis-py, Django, or aiocache (depending on your cache backend)

## Installation

Install the base package using pip:

```bash
pip install lasier
```

With specific cache backend support:

```bash
# For Redis
pip install lasier redis

# For Django
pip install lasier django

# For aiocache
pip install lasier aiocache
```

## Quick Start

Here's a simple example using the synchronous circuit breaker with Redis:

```python
from redis import Redis
from lasier.adapters.caches import RedisAdapter
from lasier.circuit_breaker.rules import MaxFailuresRule
from lasier.circuit_breaker.sync import CircuitBreaker

# Setup
redis_client = Redis(host='localhost', port=6379, db=0)
cache = RedisAdapter(redis_client)
rule = MaxFailuresRule(max_failures=5, failure_cache_key='my_service')

# Use as context manager
with CircuitBreaker(rule=rule, cache=cache, failure_exception=Exception):
    # Your code that might fail
    response = call_external_service()

# Or as a decorator
@CircuitBreaker(rule=rule, cache=cache, failure_exception=Exception)
def call_external_service():
    # Your code here
    pass
```

## Usage

To use Lasier circuit breaker, you need two components:
1. **Rule**: Defines when the circuit should open or close
2. **Cache**: Storage backend for maintaining circuit state

### Rule

A `Rule` determines when the circuit breaker should open based on failure metrics. Lasier provides two built-in rules:

#### 1. MaxFailuresRule

Opens the circuit when the total number of failures reaches a threshold. This is the simplest rule and is ideal when you want to fail fast after a fixed number of errors.

```python
from lasier.circuit_breaker.rules import MaxFailuresRule

rule = MaxFailuresRule(
    max_failures=5,  # Open circuit after 5 failures
    failure_cache_key='payment_service_failures'
)
```

**Use Case**: When you want to immediately stop requests after a specific number of consecutive failures, such as protecting against a completely down service.

##### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `max_failures` | int | Maximum number of failures before opening the circuit |
| `failure_cache_key` | str | Cache key for storing and tracking failure count |

#### 2. PercentageFailuresRule

Opens the circuit when the percentage of failures exceeds a threshold, but only after a minimum number of requests. This prevents premature circuit opening due to a small sample size.

```python
from lasier.circuit_breaker.rules import PercentageFailuresRule

rule = PercentageFailuresRule(
    max_failures_percentage=50,  # Open if >50% of requests fail
    failure_cache_key='api_failures',
    min_accepted_requests=100,  # Need at least 100 requests before evaluating
    request_cache_key='api_requests'
)
```

**Use Case**: When you want to tolerate some failures but open the circuit if the error rate becomes too high. Ideal for flaky services or network issues.

##### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `max_failures_percentage` | int | Maximum failure percentage (0-100) before opening |
| `failure_cache_key` | str | Cache key for storing failure count |
| `min_accepted_requests` | int | Minimum requests needed before percentage is evaluated |
| `request_cache_key` | str | Cache key for storing total request count |

### Circuit Breaker

The Circuit Breaker can be used in two ways: as a **context manager** or as a **decorator**.

#### As a Context Manager

Synchronous example:

```python
from lasier.circuit_breaker.sync import CircuitBreaker

def call_payment_service():
    with CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=ServiceUnavailableError,
        catch_exceptions=(RequestException, Timeout)
    ):
        # Your code that might fail
        response = requests.post('https://payment-api.example.com/charge')
        return response.json()
```

Asynchronous example:

```python
from lasier.circuit_breaker.asyncio import CircuitBreaker
import httpx

async def call_payment_service():
    async with CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=ServiceUnavailableError,
        catch_exceptions=(httpx.RequestError, httpx.TimeoutException)
    ):
        async with httpx.AsyncClient() as client:
            response = await client.post('https://payment-api.example.com/charge')
            return response.json()
```

#### As a Decorator

Synchronous example:

```python
from lasier.circuit_breaker.sync import circuit_breaker

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ServiceUnavailableError,
    catch_exceptions=(RequestException, Timeout)
)
def call_payment_service():
    response = requests.post('https://payment-api.example.com/charge')
    return response.json()
```

Asynchronous example:

```python
from lasier.circuit_breaker.asyncio import circuit_breaker

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ServiceUnavailableError,
    catch_exceptions=(httpx.RequestError, httpx.TimeoutException)
)
async def call_payment_service():
    async with httpx.AsyncClient() as client:
        response = await client.post('https://payment-api.example.com/charge')
        return response.json()
```

#### Sync vs Async

The **sync** and **async** implementations follow the same interface. Simply change the import path:

- **Synchronous**: `from lasier.circuit_breaker.sync import CircuitBreaker`
- **Asynchronous**: `from lasier.circuit_breaker.asyncio import CircuitBreaker`

#### Parameters

| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `rule` | BaseRule | Rule instance that determines when to open the circuit | Required |
| `cache` | Cache | Storage backend for circuit state | Required |
| `failure_exception` | Exception | Exception raised when circuit opens or max failures exceeded | Required |
| `failure_timeout` | int/float | Time window (seconds) for counting failures | 60 |
| `circuit_timeout` | int/float | Duration (seconds) the circuit stays open | 60 |
| `catch_exceptions` | tuple | Exceptions to catch and count as failures | (Exception,) |

> **⚠️ Important**: The `failure_timeout` and `circuit_timeout` values are in **seconds**. If your cache library expects milliseconds, you'll need to adjust accordingly.

### Circuit State Storage

Lasier uses a cache/storage backend to maintain the circuit breaker state, including:
- Current circuit status (open/closed)
- Failure count
- Request count (for percentage-based rules)

#### Storage Interface

The storage backend must implement the following interface:

```python
from lasier.types import Timeout  # Timeout = Optional[Union[int, float]]

class Storage:
    """Synchronous storage interface."""
    
    def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add key only if it doesn't exist."""
        pass

    def set(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Set key, overwriting if exists."""
        pass

    def incr(self, key: str) -> int:
        """Increment key by 1."""
        pass

    def get(self, key: str) -> int:
        """Get value for key."""
        pass

    def expire(self, key: str, timeout: Timeout = None) -> None:
        """Set expiry timeout on key."""
        pass

    def delete(self, key: str) -> None:
        """Delete key."""
        pass

    def flushdb(self) -> None:
        """Clear all keys (mainly for testing)."""
        pass
```

#### Async Storage Interface

For async circuit breakers, use the same interface with async/await syntax:

```python
class AsyncStorage:
    """Asynchronous storage interface."""
    
    async def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        pass
    
    async def set(self, key: str, value: int, timeout: Timeout = None) -> None:
        pass
    
    # ... other methods with async def
```

#### Custom Storage

You can use any cache/storage that implements this interface. For example, a simple in-memory dictionary (not recommended for production):

```python
class MemoryStorage:
    def __init__(self):
        self._data = {}
    
    def add(self, key, value, timeout=None):
        if key not in self._data:
            self._data[key] = value
    
    def set(self, key, value, timeout=None):
        self._data[key] = value
    
    def incr(self, key):
        self._data[key] = self._data.get(key, 0) + 1
        return self._data[key]
    
    def get(self, key):
        return self._data.get(key)
    
    # ... implement other methods
```

### Adapters

Lasier provides adapters for popular cache backends, making integration seamless.

#### Redis Adapter

For [redis-py](https://github.com/andymccurdy/redis-py):

```python
from redis import Redis
from lasier.adapters.caches import RedisAdapter

redis_client = Redis(
    host='localhost',
    port=6379,
    db=0,
    decode_responses=False
)
cache = RedisAdapter(redis_client)
```

#### Django Cache Adapter

For Django's cache framework (synchronous):

```python
from django.core.cache import cache
from lasier.adapters.caches import DjangoAdapter

cache_adapter = DjangoAdapter(cache)
```

For Django's async cache (Django 4.1+):

```python
from django.core.cache import cache
from lasier.adapters.caches import DjangoAsyncAdapter

cache_adapter = DjangoAsyncAdapter(cache)
```

**Django Settings Example:**

```python
# settings.py
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}
```

#### Aiocache Adapter

For [aiocache](https://github.com/aio-libs/aiocache):

```python
from aiocache import Cache
from lasier.adapters.caches import AiocacheAdapter

cache = Cache(Cache.REDIS, endpoint='localhost', port=6379)
cache_adapter = AiocacheAdapter(cache)
```

#### Available Adapters

| Library | Adapter | Type | Import Path |
|---------|---------|------|-------------|
| redis-py | `RedisAdapter` | Sync | `lasier.adapters.caches.RedisAdapter` |
| Django Cache | `DjangoAdapter` | Sync | `lasier.adapters.caches.DjangoAdapter` |
| Django Cache | `DjangoAsyncAdapter` | Async | `lasier.adapters.caches.DjangoAsyncAdapter` |
| aiocache | `AiocacheAdapter` | Async | `lasier.adapters.caches.AiocacheAdapter` |

## Advanced Examples

### Complete Microservice Protection

Here's a complete example of protecting a microservice call with circuit breaker:

```python
import requests
from redis import Redis
from lasier.adapters.caches import RedisAdapter
from lasier.circuit_breaker.rules import PercentageFailuresRule
from lasier.circuit_breaker.sync import circuit_breaker

# Setup (typically done once at application startup)
redis_client = Redis(host='redis', port=6379, db=0)
cache = RedisAdapter(redis_client)

rule = PercentageFailuresRule(
    max_failures_percentage=30,
    failure_cache_key='user_service_failures',
    min_accepted_requests=10,
    request_cache_key='user_service_requests'
)

class ServiceUnavailable(Exception):
    """Raised when circuit breaker is open."""
    pass

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ServiceUnavailable,
    catch_exceptions=(requests.RequestException, requests.Timeout),
    failure_timeout=60,  # Count failures over 60 seconds
    circuit_timeout=30   # Keep circuit open for 30 seconds
)
def get_user_profile(user_id: int) -> dict:
    """Fetch user profile from external service."""
    response = requests.get(
        f'https://user-service.example.com/users/{user_id}',
        timeout=5
    )
    response.raise_for_status()
    return response.json()

# Usage
try:
    user = get_user_profile(123)
    print(f"User: {user['name']}")
except ServiceUnavailable:
    # Circuit is open - use fallback
    print("User service temporarily unavailable")
    user = get_user_from_cache(123)
except requests.RequestException as e:
    # Other request errors
    print(f"Request failed: {e}")
```

### Async Web Scraping with Circuit Breaker

Protect async web scraping operations:

```python
import asyncio
import httpx
from redis.asyncio import Redis
from lasier.adapters.caches import RedisAdapter
from lasier.circuit_breaker.rules import MaxFailuresRule
from lasier.circuit_breaker.asyncio import circuit_breaker

# Setup for async
redis_client = Redis(host='redis', port=6379, db=0)
cache = RedisAdapter(redis_client)

rule = MaxFailuresRule(
    max_failures=3,
    failure_cache_key='scraper_failures'
)

class ScraperError(Exception):
    pass

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ScraperError,
    catch_exceptions=(httpx.HTTPError, asyncio.TimeoutError),
    circuit_timeout=120  # Wait 2 minutes before retry
)
async def scrape_website(url: str) -> str:
    """Scrape website with circuit breaker protection."""
    async with httpx.AsyncClient() as client:
        response = await client.get(url, timeout=10.0)
        response.raise_for_status()
        return response.text

async def main():
    urls = [
        'https://example.com/page1',
        'https://example.com/page2',
        'https://example.com/page3'
    ]
    
    for url in urls:
        try:
            content = await scrape_website(url)
            print(f"Scraped {len(content)} bytes from {url}")
        except ScraperError:
            print(f"Circuit open - skipping {url}")
        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        await asyncio.sleep(1)  # Rate limiting

if __name__ == '__main__':
    asyncio.run(main())
```

### Django Integration

Integration with Django views:

```python
# views.py
from django.core.cache import cache
from django.http import JsonResponse
from lasier.adapters.caches import DjangoAdapter
from lasier.circuit_breaker.rules import PercentageFailuresRule
from lasier.circuit_breaker.sync import circuit_breaker
import requests

cache_adapter = DjangoAdapter(cache)

rule = PercentageFailuresRule(
    max_failures_percentage=40,
    failure_cache_key='payment_api_failures',
    min_accepted_requests=20,
    request_cache_key='payment_api_requests'
)

class PaymentServiceError(Exception):
    pass

@circuit_breaker(
    rule=rule,
    cache=cache_adapter,
    failure_exception=PaymentServiceError,
    catch_exceptions=(requests.RequestException,)
)
def process_payment(amount: float, customer_id: str) -> dict:
    response = requests.post(
        'https://payment-api.example.com/charge',
        json={'amount': amount, 'customer_id': customer_id},
        timeout=5
    )
    response.raise_for_status()
    return response.json()

def checkout_view(request):
    try:
        result = process_payment(
            amount=request.POST['amount'],
            customer_id=request.user.id
        )
        return JsonResponse({'success': True, 'transaction_id': result['id']})
    except PaymentServiceError:
        return JsonResponse({
            'success': False,
            'error': 'Payment service temporarily unavailable'
        }, status=503)
```

### Multiple Circuit Breakers

Managing multiple services with different circuit breakers:

```python
from dataclasses import dataclass
from typing import Dict
from redis import Redis
from lasier.adapters.caches import RedisAdapter
from lasier.circuit_breaker.rules import MaxFailuresRule
from lasier.circuit_breaker.sync import CircuitBreaker

@dataclass
class ServiceConfig:
    name: str
    max_failures: int
    circuit_timeout: int
    failure_exception: type

class CircuitBreakerManager:
    """Manage multiple circuit breakers for different services."""
    
    def __init__(self, redis_client: Redis):
        self.cache = RedisAdapter(redis_client)
        self.breakers: Dict[str, CircuitBreaker] = {}
    
    def register_service(self, config: ServiceConfig):
        """Register a new service with its own circuit breaker."""
        rule = MaxFailuresRule(
            max_failures=config.max_failures,
            failure_cache_key=f'{config.name}_failures'
        )
        
        breaker = CircuitBreaker(
            rule=rule,
            cache=self.cache,
            failure_exception=config.failure_exception,
            circuit_timeout=config.circuit_timeout
        )
        
        self.breakers[config.name] = breaker
    
    def get_breaker(self, service_name: str) -> CircuitBreaker:
        """Get circuit breaker for a service."""
        return self.breakers[service_name]

# Usage
redis_client = Redis(host='localhost', port=6379)
manager = CircuitBreakerManager(redis_client)

# Register services
manager.register_service(ServiceConfig(
    name='payment',
    max_failures=5,
    circuit_timeout=60,
    failure_exception=PaymentServiceError
))

manager.register_service(ServiceConfig(
    name='inventory',
    max_failures=10,
    circuit_timeout=30,
    failure_exception=InventoryServiceError
))

# Use breakers
with manager.get_breaker('payment'):
    process_payment()

with manager.get_breaker('inventory'):
    check_inventory()
```

## Best Practices

### 1. Choose the Right Rule

- **MaxFailuresRule**: Use when you want to fail fast after a specific number of errors
  - Best for: Critical services, services with binary success/failure
  - Example: Payment processing, authentication services

- **PercentageFailuresRule**: Use when you can tolerate some failures
  - Best for: Non-critical services, services with expected occasional failures
  - Example: Analytics, logging, recommendation engines

### 2. Set Appropriate Timeouts

```python
# Short-lived operations (APIs, microservices)
CircuitBreaker(
    failure_timeout=30,   # Count failures over 30 seconds
    circuit_timeout=15,   # Retry after 15 seconds
    ...
)

# Long-lived operations (batch jobs, reports)
CircuitBreaker(
    failure_timeout=300,  # Count failures over 5 minutes
    circuit_timeout=120,  # Retry after 2 minutes
    ...
)
```

### 3. Use Specific Exception Catching

Only catch exceptions that indicate service failure, not programming errors:

```python
# Good
catch_exceptions=(
    requests.Timeout,
    requests.ConnectionError,
    requests.HTTPError
)

# Bad - too broad
catch_exceptions=(Exception,)
```

### 4. Implement Fallback Mechanisms

Always have a fallback when the circuit opens:

```python
def get_recommendations(user_id: int) -> list:
    try:
        with circuit_breaker:
            return fetch_personalized_recommendations(user_id)
    except CircuitOpenError:
        # Fallback to generic recommendations
        return get_popular_items()
```

### 5. Monitor Circuit Breaker State

Log circuit breaker events for monitoring:

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('lasier')

# Lasier automatically logs circuit events at INFO and CRITICAL levels
```

### 6. Use Descriptive Cache Keys

Make cache keys meaningful for debugging:

```python
# Good
failure_cache_key='payment_service_v2_failures'
request_cache_key='payment_service_v2_requests'

# Bad
failure_cache_key='cb1'
request_cache_key='cb1_req'
```

### 7. Test Your Circuit Breaker

```python
def test_circuit_opens_after_failures(cache):
    rule = MaxFailuresRule(max_failures=3, failure_cache_key='test')
    breaker = CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=TestException
    )
    
    # Trigger failures
    for _ in range(3):
        with pytest.raises(ValueError):
            with breaker:
                raise ValueError("Service error")
    
    # Circuit should now be open
    with pytest.raises(TestException):
        with breaker:
            pass  # This should fail immediately
```

### 8. Consider Half-Open State

After circuit timeout expires, the circuit automatically closes. Consider implementing exponential backoff for gradual recovery:

```python
def call_with_backoff(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return func()
        except CircuitOpenError:
            wait_time = 2 ** attempt  # Exponential backoff
            time.sleep(wait_time)
    raise ServiceUnavailableError("Max retries exceeded")
```

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details on:
- Setting up the development environment
- Running tests
- Code style guidelines
- Submitting pull requests

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Credits

Developed and maintained by [LuizaLabs](https://github.com/luizalabs).

## Related Resources

- [Release It! by Michael Nygard](https://pragprog.com/titles/mnee/release-it/)
- [Circuit Breaker Pattern - Martin Fowler](https://martinfowler.com/bliki/CircuitBreaker.html)
- [Microservices Patterns - Circuit Breaker](https://microservices.io/patterns/reliability/circuit-breaker.html)
