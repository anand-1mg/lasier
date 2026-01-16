# Lasier
A sync/async circuit breaker implementation.

[![Build Status](https://github.com/luizalabs/lasier/actions/workflows/main.yaml/badge.svg)](https://github.com/luizalabs/lasier/actions)

Lasier implements the circuit breaker pattern for Python services so you can
fail fast and recover safely.

According to Nygard in the book [Release It!](http://pragprog.com/titles/mnee/release-it):

> [...] circuit breakers protect overeager gadget hounds from burning their houses down. The principle is the same: detect excess usage, fail first, and open the circuit. More abstractly, the circuit breaker exists to allow one subsystem (an electrical circuit) to fail (excessive current draw, possibly from a short circuit) without destroying the entire system (the house). Furthermore, once the danger has passed, the circuit breaker can be reset to restore full function to the system.

## Requirements
* Python >= 3.8

## Installation
Using `pip`:

```
pip install lasier
```

## Usage
To use Lasier you need a `rule` and a `cache` (the circuit state storage).
The sync and async APIs are symmetric, so you only switch the import path:

* `lasier.circuit_breaker.sync`: sync implementation
* `lasier.circuit_breaker.asyncio`: async implementation

### Quick start (sync context manager)
```python
from lasier.circuit_breaker.rules import MaxFailuresRule
from lasier.circuit_breaker.sync import CircuitBreaker

rule = MaxFailuresRule(max_failures=5, failure_cache_key='my_cb')
cache = ...  # any cache implementation or adapter

with CircuitBreaker(
    rule=rule,
    cache=cache,
    failure_exception=ValueError,
    catch_exceptions=(KeyError, TypeError),
):
    # protected code
```

### Quick start (async decorator)
```python
from lasier.circuit_breaker.rules import PercentageFailuresRule
from lasier.circuit_breaker.asyncio import circuit_breaker

rule = PercentageFailuresRule(
    max_failures_percentage=60,
    failure_cache_key='my_cb',
    min_accepted_requests=100,
    request_cache_key='my_cb_request',
)
cache = ...  # async cache implementation or adapter

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ValueError,
    catch_exceptions=(KeyError, TypeError),
)
async def some_protected_func():
    # protected code
    ...
```

### Rules
A `Rule` defines when the circuit opens or closes.

#### MaxFailuresRule
Opens the circuit after a maximum number of failures.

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
Opens the circuit based on a percentage of failures.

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
| min\_accepted\_requests | Minimum accepted requests before opening |
| request\_cache\_key | Cache key where the number of requests is incremented |

### Circuit breaker
You can use the Lasier circuit breaker as a context manager:

```python
from lasier.circuit_breaker.sync import CircuitBreaker

...

def some_protected_func():
    with CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=ValueError,
        catch_exceptions=(KeyError, TypeError),
    ):
        # some process
```
Or as a decorator:

```python
from lasier.circuit_breaker.asyncio import circuit_breaker

...

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ValueError,
    catch_exceptions=(KeyError, TypeError),
)
async def some_protected_func():
    # some process
```

##### Arguments
| Argument | Definition |
|----------|------------|
| rule | Instance of class [rule](https://github.com/luizalabs/lasier#rules). |
| cache | Instance of the circuit breaker [state storage](https://github.com/luizalabs/lasier#circuit-state-storage). |
| failure\_exception | Exception to be raised when it exceeds the maximum number of errors and when the circuit is open. |
| failure\_timeout | Failure window in seconds (default 60). |
| circuit\_timeout | Time the circuit stays open in seconds (default 60). |
| catch\_exceptions | Exceptions to count as failures (default: `Exception`). |

> **WARNING**: The `failure_timeout` and `circuit_timeout` values are passed to
> the cache. If your cache expects milliseconds instead of seconds for timeouts,
> adjust accordingly.

## Circuit state storage
Lasier uses a cache to store the circuit state and counters. The sync cache
interface is shown below (the async version mirrors these methods):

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

    def expire(self, key: str, timeout: Timeout = None) -> None:
        pass

    def delete(self, key: str) -> None:
        pass

    def flushdb(self) -> None:
        pass
```

> For async usage, implement the same methods with `async def`, for example:
> `async def set(self, key: str, value: int, timeout: Optional[int]) -> None`

So you can use any cache/storage that respects that interface.

## Adapters
Lasier ships adapters for popular cache backends. If you use
[redis-py](https://github.com/andymccurdy/redis-py), import
`lasier.adapters.caches.RedisAdapter`:

```python
from lasier.adapters.caches import RedisAdapter
from redis import Redis

cache = RedisAdapter(Redis(host='localhost', port=6479, db=0))
```

### Implemented adapters
| Lib                | Adapter                                       |
|--------------------| --------------------------------------------- |
| redis-py           | `lasier.adapters.caches.RedisAdapter`         |
| django-cache       | `lasier.adapters.caches.DjangoAdapter`        |
| django-cache-async | `lasier.adapters.caches.DjangoAsyncAdapter`   |
| aiocache           | `lasier.adapters.caches.AiocacheAdapter`      |
