# Lasier

A sync/async circuit breaker implementation for Python.

[![Build Status](https://github.com/luizalabs/lasier/actions/workflows/main.yaml/badge.svg)](https://github.com/luizalabs/lasier/actions)
[![PyPI version](https://badge.fury.io/py/lasier.svg)](https://badge.fury.io/py/lasier)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Table of Contents

- [Overview](#overview)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
  - [Rules](#rules)
  - [Circuit Breaker](#circuit-breaker)
  - [Circuit State Storage](#circuit-state-storage)
  - [Adapters](#adapters)
- [Examples](#examples)
- [Development](#development)
- [License](#license)

## Overview

According to Nygard in his masterpiece book [Release It!](http://pragprog.com/titles/mnee/release-it):

> [...] circuit breakers protect overeager gadget hounds from burning their houses down. The principle is the same: detect excess usage, fail first, and open the circuit. More abstractly, the circuit breaker exists to allow one subsystem (an electrical circuit) to fail (excessive current draw, possibly from a short circuit) without destroying the entire system (the house). Furthermore, once the danger has passed, the circuit breaker can be reset to restore full function to the system.

Lasier provides both synchronous and asynchronous circuit breaker implementations, allowing you to prevent cascading failures in distributed systems and microservices architectures.

## Requirements

* Python >= 3.8

## Installation

Using `pip`:

```bash
pip install lasier
```

Using `poetry`:

```bash
poetry add lasier
```

## Usage

To use Lasier circuit breaker you'll need two components:
1. A `rule` - defines when the circuit should open or close
2. A `cache` - stores the circuit state

### Rules

A `Rule` is the mechanism that defines when the circuit will open or close. Lasier provides two built-in rules:

#### MaxFailuresRule
Rule to open circuit based on maximum number of failures

```python
from lasier.circuit_breaker.rules import MaxFailuresRule

rule = MaxFailuresRule(
    max_failures=500,
    failure_cache_key='my_cb'
)
```

##### Arguments
| Argument | Definition |
|----------|------------|
| max\_failures | Maximum number of errors |
| failure\_cache\_key | Cache key where the number of errors is incremented |

#### PercentageFailuresRule
Rule to open circuit based on a percentage of failures

```python
from lasier.circuit_breaker.rules import PercentageFailuresRule

rule = PercentageFailuresRule(
    max_failures_percentage=60,
    failure_cache_key='my_cb',
    min_accepted_requests=100,
    request_cache_key='my_cb_request'
)
```

##### Arguments
| Argument | Definition |
|----------|------------|
| max\_failures\_percentage | Maximum percentage of errors |
| failure\_cache\_key | Cache key where the number of errors is incremented |
| min\_accepted\_requests | Minimum number of requests accepted to not open circuit breaker |
| request\_cache\_key | Cache key where the number of requests is incremented |

### Circuit Breaker
You can use the Lasier circuit breaker with a *context\_manager* f.ex:

```python
from lasier.circuit_breaker.sync import CircuitBreaker

...

def some_protected_func():
    with CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=ValueError,
        catch_exceptions=(KeyError, TypeError)
    ):
        # some process
```
Or a _decorator_, f.ex:

```python
from lasier.circuit_breaker.asyncio import circuit_breaker

...

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ValueError,
    catch_exceptions=(KeyError, TypeError)
)
async def some_protected_func():
    # some process
```

The **sync** and **async** implementations follow the same interface, so you only need to change the import path:

* `lasier.circuit_breaker.sync`: for synchronous implementation
* `lasier.circuit_breaker.asyncio`: for asynchronous implementation

##### Arguments
| Argument | Definition |
|----------|------------|
| rule | Instance of class [rule](https://github.com/luizalabs/lasier#rule). |
| cache | Instance of the circuit breaker [state storage](https://github.com/luizalabs/lasier#circuit-state-storage). |
| failure\_exception | Exception to be raised when it exceeds the maximum number of errors and when the circuit is open. |
| failure\_timeout | This value is set on first error. It is used to validate the number of errors by time. (seconds, default 60) |
| circuit\_timeout | Time that the circuit will be open. (seconds, default 60) |
| catch\_exceptions | List of exceptions catched to increase the number of errors. |

> **WARNING**: The args `failure_timeout` and `circuit_timeout` will be used on state storage commands so if you'll use libs that expects milliseconds instead of seconds on `timeout` arguments maybe you'll get yourself in trouble

## Circuit state storage
Lasier works with a storage to register the current state of the circuit, number of failures, etc. That storage respects the follow interface:

```python
from lasier.types import Timeout  # Timeout = Optional[Union[int, float]]


class Storage:

    def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        pass

    def set(self, key: str, value: int, timeout: Timeout = None) -> None:
        pass

    def incr(self, key: str) -> int:
        pass

    def get(self, key: str) -> int:
        pass

    def expire(key: str, timeout: Timeout = None) -> None:
        pass

    def delete(self, key: str) -> None:
        pass

    def flushdb(self) -> None:
        pass
```

> For `async` circuit breaker, lasier works with that same interface however with async syntax, f.ex: `async def set(self, key=str, value=int, timeout=Optional[int])`

So you can use any cache/storage that respects that interface.

### Adapters

Lasier provides ready-to-use adapters for popular caching libraries.

#### Redis Adapter

For [redis-py](https://github.com/andymccurdy/redis-py):

```python
from lasier.adapters.caches import RedisAdapter
from redis import Redis

cache = RedisAdapter(Redis(host='localhost', port=6379, db=0))
```

#### Django Cache Adapter

For Django's cache framework:

```python
from lasier.adapters.caches import DjangoAdapter
from django.core.cache import cache

cache_adapter = DjangoAdapter(cache)
```

For async Django cache:

```python
from lasier.adapters.caches import DjangoAsyncAdapter
from django.core.cache import cache

cache_adapter = DjangoAsyncAdapter(cache)
```

#### Aiocache Adapter

For [aiocache](https://github.com/aio-libs/aiocache):

```python
from lasier.adapters.caches import AiocacheAdapter
from aiocache import Cache

cache = AiocacheAdapter(Cache())
```

#### Available Adapters

| Library            | Adapter                                       | Type  |
|--------------------| --------------------------------------------- |-------|
| redis-py           | `lasier.adapters.caches.RedisAdapter`         | Sync  |
| django-cache       | `lasier.adapters.caches.DjangoAdapter`        | Sync  |
| django-cache-async | `lasier.adapters.caches.DjangoAsyncAdapter`   | Async |
| aiocache           | `lasier.adapters.caches.AiocacheAdapter`      | Async |

## Examples

### Complete Example with MaxFailuresRule

```python
from lasier.circuit_breaker.sync import CircuitBreaker
from lasier.circuit_breaker.rules import MaxFailuresRule
from lasier.adapters.caches import RedisAdapter
from redis import Redis

# Setup cache
cache = RedisAdapter(Redis(host='localhost', port=6379, db=0))

# Create rule
rule = MaxFailuresRule(
    max_failures=5,
    failure_cache_key='my_service_cb'
)

# Use as context manager
def call_external_service():
    with CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=ServiceUnavailableError,
        catch_exceptions=(ConnectionError, TimeoutError)
    ):
        # Your code here
        response = requests.get('https://api.example.com/data')
        return response.json()
```

### Complete Example with PercentageFailuresRule (Async)

```python
from lasier.circuit_breaker.asyncio import circuit_breaker
from lasier.circuit_breaker.rules import PercentageFailuresRule
from lasier.adapters.caches import AiocacheAdapter
from aiocache import Cache
import aiohttp

# Setup cache
cache = AiocacheAdapter(Cache())

# Create rule
rule = PercentageFailuresRule(
    max_failures_percentage=50,
    failure_cache_key='my_service_failures',
    min_accepted_requests=10,
    request_cache_key='my_service_requests'
)

# Use as decorator
@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ServiceUnavailableError,
    catch_exceptions=(aiohttp.ClientError, asyncio.TimeoutError),
    failure_timeout=120,
    circuit_timeout=60
)
async def fetch_data():
    async with aiohttp.ClientSession() as session:
        async with session.get('https://api.example.com/data') as response:
            return await response.json()
```

## Development

### Setup

Clone the repository and install dependencies:

```bash
git clone https://github.com/luizalabs/lasier.git
cd lasier
make install
```

### Running Tests

```bash
make test
```

To run tests with coverage:

```bash
make coverage
```

### Code Quality

Run linting and type checking:

```bash
make check
```

Format code with black and isort:

```bash
poetry run black lasier tests
poetry run isort lasier tests
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

Inspired by Michael T. Nygard's book [Release It!](http://pragprog.com/titles/mnee/release-it)
