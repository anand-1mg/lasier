# API Reference

Complete API documentation for all Lasier classes and methods.

## Circuit Breakers

### CircuitBreaker (Sync)

**Module**: `lasier.circuit_breaker.sync`

Synchronous circuit breaker implementation.

#### Constructor

```python
CircuitBreaker(
    rule: BaseRule,
    cache: Any,
    failure_exception: Type[Exception],
    failure_timeout: Timeout = 60,
    circuit_timeout: Timeout = 60,
    catch_exceptions: Optional[Iterable[Type[Exception]]] = None
)
```

**Parameters**:

- `rule` (BaseRule): Rule instance that determines when to open the circuit
- `cache` (Any): Cache/storage backend for circuit state
- `failure_exception` (Type[Exception]): Exception to raise when circuit opens
- `failure_timeout` (int/float, optional): Time window for counting failures in seconds. Default: 60
- `circuit_timeout` (int/float, optional): Duration the circuit stays open in seconds. Default: 60
- `catch_exceptions` (tuple, optional): Exceptions to catch and count as failures. Default: (Exception,)

#### Methods

##### `is_circuit_open() -> bool`

Check if the circuit is currently open.

**Returns**: `bool` - True if circuit is open, False otherwise

**Example**:
```python
breaker = CircuitBreaker(rule=rule, cache=cache, failure_exception=Exception)
if breaker.is_circuit_open():
    print("Circuit is open!")
```

##### `get_total_failures() -> int`

Get the current count of failures.

**Returns**: `int` - Number of failures recorded

##### `get_total_requests() -> int`

Get the current count of requests.

**Returns**: `int` - Number of requests recorded, or 0 if not tracked

##### `open_circuit() -> None`

Manually open the circuit breaker.

#### Usage as Context Manager

```python
with CircuitBreaker(rule=rule, cache=cache, failure_exception=MyError):
    # Protected code
    pass
```

#### Usage as Decorator

```python
@circuit_breaker(rule=rule, cache=cache, failure_exception=MyError)
def my_function():
    # Protected code
    pass
```

---

### CircuitBreaker (Async)

**Module**: `lasier.circuit_breaker.asyncio`

Asynchronous circuit breaker implementation.

#### Constructor

Same as synchronous version.

#### Methods

All methods are async (prefixed with `async`):

##### `async is_circuit_open() -> bool`
##### `async get_total_failures() -> int`
##### `async get_total_requests() -> int`
##### `async open_circuit() -> None`

#### Usage as Async Context Manager

```python
async with CircuitBreaker(rule=rule, cache=cache, failure_exception=MyError):
    # Protected async code
    await some_async_function()
```

#### Usage as Async Decorator

```python
@circuit_breaker(rule=rule, cache=cache, failure_exception=MyError)
async def my_async_function():
    # Protected async code
    await some_async_function()
```

---

## Rules

### BaseRule

**Module**: `lasier.circuit_breaker.rules.base`

Abstract base class for circuit breaker rules.

#### Constructor

```python
BaseRule(
    failure_cache_key: str,
    request_cache_key: Optional[str] = None
)
```

**Parameters**:

- `failure_cache_key` (str): Cache key for storing failure count
- `request_cache_key` (str, optional): Cache key for storing request count

#### Abstract Methods

##### `should_open_circuit(total_failures: int, total_requests: int) -> bool`

Determine if the circuit should open based on current metrics.

**Parameters**:
- `total_failures` (int): Current count of failures
- `total_requests` (int): Current count of requests

**Returns**: `bool` - True if circuit should open

##### `log_increase_failures(total_failures: int, total_requests: int) -> None`

Log information when failure count is incremented.

---

### MaxFailuresRule

**Module**: `lasier.circuit_breaker.rules`

Rule that opens the circuit after a fixed number of failures.

#### Constructor

```python
MaxFailuresRule(
    max_failures: int,
    failure_cache_key: str
)
```

**Parameters**:

- `max_failures` (int): Maximum number of failures before opening circuit
- `failure_cache_key` (str): Cache key for storing failure count

**Example**:

```python
from lasier.circuit_breaker.rules import MaxFailuresRule

rule = MaxFailuresRule(
    max_failures=5,
    failure_cache_key='payment_service_failures'
)
```

**Use Cases**:
- Services that should fail fast after a few errors
- Critical operations where any significant failure indicates a problem
- Services with binary success/failure

---

### PercentageFailuresRule

**Module**: `lasier.circuit_breaker.rules`

Rule that opens the circuit when failure percentage exceeds a threshold.

#### Constructor

```python
PercentageFailuresRule(
    max_failures_percentage: int,
    failure_cache_key: str,
    min_accepted_requests: int,
    request_cache_key: str
)
```

**Parameters**:

- `max_failures_percentage` (int): Maximum failure percentage (0-100)
- `failure_cache_key` (str): Cache key for storing failure count
- `min_accepted_requests` (int): Minimum requests needed before percentage is evaluated
- `request_cache_key` (str): Cache key for storing request count

**Example**:

```python
from lasier.circuit_breaker.rules import PercentageFailuresRule

rule = PercentageFailuresRule(
    max_failures_percentage=50,
    failure_cache_key='api_failures',
    min_accepted_requests=100,
    request_cache_key='api_requests'
)
```

**Use Cases**:
- Services that can tolerate some failures
- APIs with expected occasional errors
- Services with rate limiting or throttling

---

## Adapters

### RedisAdapter

**Module**: `lasier.adapters.caches`

Adapter for redis-py library.

#### Constructor

```python
RedisAdapter(cache: Redis)
```

**Parameters**:
- `cache` (Redis): redis-py Redis client instance

**Example**:

```python
from redis import Redis
from lasier.adapters.caches import RedisAdapter

redis_client = Redis(
    host='localhost',
    port=6379,
    db=0,
    decode_responses=False
)
adapter = RedisAdapter(redis_client)
```

**Configuration Options**:

```python
# With connection pool
from redis import Redis, ConnectionPool

pool = ConnectionPool(
    host='localhost',
    port=6379,
    db=0,
    max_connections=50
)
redis_client = Redis(connection_pool=pool)
adapter = RedisAdapter(redis_client)
```

---

### DjangoAdapter

**Module**: `lasier.adapters.caches`

Adapter for Django's synchronous cache framework.

#### Constructor

```python
DjangoAdapter(cache: Any)
```

**Parameters**:
- `cache` (Any): Django cache instance

**Example**:

```python
from django.core.cache import cache
from lasier.adapters.caches import DjangoAdapter

adapter = DjangoAdapter(cache)
```

**Django Configuration**:

```python
# settings.py
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}
```

---

### DjangoAsyncAdapter

**Module**: `lasier.adapters.caches`

Adapter for Django's asynchronous cache framework (Django 4.1+).

#### Constructor

```python
DjangoAsyncAdapter(cache: Any)
```

**Parameters**:
- `cache` (Any): Django cache instance

**Example**:

```python
from django.core.cache import cache
from lasier.adapters.caches import DjangoAsyncAdapter

adapter = DjangoAsyncAdapter(cache)
```

**Requirements**:
- Django 4.1 or higher
- Async-compatible cache backend

---

### AiocacheAdapter

**Module**: `lasier.adapters.caches`

Adapter for aiocache library.

#### Constructor

```python
AiocacheAdapter(cache: Cache)
```

**Parameters**:
- `cache` (Cache): aiocache Cache instance

**Example**:

```python
from aiocache import Cache
from lasier.adapters.caches import AiocacheAdapter

cache = Cache(
    Cache.REDIS,
    endpoint='localhost',
    port=6379,
    namespace='myapp'
)
adapter = AiocacheAdapter(cache)
```

**Supported Backends**:
- Redis
- Memcached
- Memory (for testing)

---

## Types

### Timeout

**Module**: `lasier.types`

Type alias for timeout values.

```python
Timeout = Optional[Union[int, float]]
```

Used for specifying timeout durations in seconds.

---

## Storage Interface

### Synchronous Storage Interface

```python
class Storage:
    def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add key only if it doesn't exist."""
        
    def set(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Set key, overwriting if exists."""
        
    def incr(self, key: str) -> int:
        """Increment key by 1."""
        
    def get(self, key: str) -> int:
        """Get value for key."""
        
    def expire(self, key: str, timeout: Timeout = None) -> None:
        """Set expiry timeout on key."""
        
    def delete(self, key: str) -> None:
        """Delete key."""
        
    def flushdb(self) -> None:
        """Clear all keys."""
```

### Asynchronous Storage Interface

Same methods with `async`/`await` syntax:

```python
class AsyncStorage:
    async def add(self, key: str, value: int, timeout: Timeout = None) -> None:
        """Add key only if it doesn't exist."""
    
    # ... other async methods
```

---

## Exceptions

### Circuit Open

When a circuit breaker is open, it raises the `failure_exception` specified in the constructor:

```python
class ServiceUnavailable(Exception):
    """Raised when service circuit is open."""
    pass

breaker = CircuitBreaker(
    rule=rule,
    cache=cache,
    failure_exception=ServiceUnavailable
)

try:
    with breaker:
        call_service()
except ServiceUnavailable:
    # Handle open circuit
    use_fallback()
```

### Caught Exceptions

Exceptions specified in `catch_exceptions` are caught and counted as failures:

```python
breaker = CircuitBreaker(
    rule=rule,
    cache=cache,
    failure_exception=ServiceUnavailable,
    catch_exceptions=(RequestException, Timeout)
)
```

---

## Constants

### Default Timeouts

```python
DEFAULT_FAILURE_TIMEOUT = 60  # seconds
DEFAULT_CIRCUIT_TIMEOUT = 60  # seconds
```

These are the default values used when not specified in the constructor.

---

## Logging

Lasier uses Python's standard `logging` module.

### Logger Name

```python
logger = logging.getLogger('lasier')
```

### Log Levels

- **INFO**: Failure count increases
- **CRITICAL**: Circuit opened

### Example Configuration

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Now Lasier events will be logged
```

---

## Version Information

```python
import lasier

print(lasier.__version__)  # e.g., '0.3.0'
```
