# Lasier

A sync/async circuit breaker implementation for Python

[![Build Status](https://github.com/luizalabs/lasier/actions/workflows/main.yaml/badge.svg)](https://github.com/luizalabs/lasier/actions)
[![PyPI version](https://badge.fury.io/py/lasier.svg)](https://badge.fury.io/py/lasier)
[![Python Version](https://img.shields.io/pypi/pyversions/lasier.svg)](https://pypi.org/project/lasier/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Table of Contents

- [About](#about)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
  - [Rule](#rule)
  - [Circuit Breaker](#circuit-breaker)
  - [Circuit State Storage](#circuit-state-storage)
  - [Adapters](#adapters)
- [Contributing](#contributing)
- [License](#license)
- [Support](#support)

## About

Lasier is a Python library that implements the Circuit Breaker pattern for both synchronous and asynchronous code. Circuit breakers are used to prevent cascading failures in distributed systems by detecting failures and preventing the application from repeatedly trying to execute an operation that's likely to fail.

According to Nygard in the masterpiece book [Release It!](http://pragprog.com/titles/mnee/release-it):

> [...] circuit breakers protect overeager gadget hounds from burning their houses down. The principle is the same: detect excess usage, fail first, and open the circuit. More abstractly, the circuit breaker exists to allow one subsystem (an electrical circuit) to fail (excessive current draw, possibly from a short circuit) without destroying the entire system (the house). Furthermore, once the danger has passed, the circuit breaker can be reset to restore full function to the system.

## Features

- 🔄 **Sync and Async Support** - Works with both synchronous and asynchronous code
- 📊 **Multiple Rules** - MaxFailuresRule and PercentageFailuresRule included
- 🔌 **Flexible Storage** - Pluggable storage backends (Redis, Django Cache, Aiocache)
- 🎯 **Easy to Use** - Simple decorator and context manager interfaces
- 🛡️ **Production Ready** - Battle-tested in production environments
- 🎨 **Customizable** - Easily create custom rules and storage adapters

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

## Quick Start

Here's a simple example to get you started:

```python
from lasier.circuit_breaker.sync import CircuitBreaker
from lasier.circuit_breaker.rules import MaxFailuresRule
from lasier.adapters.caches import RedisAdapter
from redis import Redis

# Setup cache
cache = RedisAdapter(Redis(host='localhost', port=6379, db=0))

# Define rule
rule = MaxFailuresRule(
    max_failures=5,
    failure_cache_key='my_service'
)

# Use as context manager
def call_external_service():
    with CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=Exception,
        catch_exceptions=(ConnectionError, TimeoutError)
    ):
        # Your code that might fail
        response = requests.get('https://api.example.com/data')
        return response.json()

# Or use as decorator
from lasier.circuit_breaker.asyncio import circuit_breaker

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=Exception,
    catch_exceptions=(ConnectionError, TimeoutError)
)
async def async_call_service():
    async with aiohttp.ClientSession() as session:
        async with session.get('https://api.example.com/data') as response:
            return await response.json()
```

## Usage

To use lasier circuit breaker you'll need a `rule` and a `cache` (the circuit state storage) instance

### Rule
A `Rule` is the mechanism that define where circuit will open or close.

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

* `lasier.circuit_breaker.sync`: for sync implementation
* `lasier.circuit_breaker.asyncio`: for async implementation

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
If you'll use Lasier with [redis-py](https://github.com/andymccurdy/redis-py) as cache, you can use `lasier.adapters.caches.redis.RedisAdapter`

```python
from lasier.adapters.caches import RedisAdapter
from redis import Redis

cache = RedisAdapter(Redis(host='localhost', port=6479, db=0))
```

#### Implemented Adapters
| Lib                | Adapter                                       |
|--------------------| --------------------------------------------- |
| redis-py           | `lasier.adapters.caches.RedisAdapter`         |
| django-cache       | `lasier.adapters.caches.DjangoAdapter`        |
| django-cache-async | `lasier.adapters.caches.DjangoAsyncAdapter`   |
| aiocache           | `lasier.adapters.caches.AiocacheAdapter`      |

## Contributing

We welcome contributions! Here's how you can help:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`make test`)
5. Run linters (`make lint`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Development Setup

```bash
# Install dependencies
poetry install

# Run tests
make test

# Run linters
make lint

# Format code
make format
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

Copyright (c) 2020 LuizaLabs

## Support

- **Issues**: Report bugs or request features via [GitHub Issues](https://github.com/luizalabs/lasier/issues)
- **Documentation**: Read the full documentation in this README
- **Source Code**: Available at [https://github.com/luizalabs/lasier](https://github.com/luizalabs/lasier)

---

Made with ❤️ by [LuizaLabs](https://github.com/luizalabs)
