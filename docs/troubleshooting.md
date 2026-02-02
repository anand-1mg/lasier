# Troubleshooting Guide

Common issues and their solutions when using Lasier circuit breakers.

## Table of Contents

- [Installation Issues](#installation-issues)
- [Configuration Problems](#configuration-problems)
- [Circuit Not Opening](#circuit-not-opening)
- [Circuit Not Closing](#circuit-not-closing)
- [Performance Issues](#performance-issues)
- [Cache/Storage Issues](#cachestorage-issues)
- [Async/Await Issues](#asyncawait-issues)
- [Testing Issues](#testing-issues)
- [Common Errors](#common-errors)

---

## Installation Issues

### ImportError: No module named 'lasier'

**Problem**: Cannot import Lasier after installation.

**Solution**:

```bash
# Verify installation
pip list | grep lasier

# Reinstall if needed
pip uninstall lasier
pip install lasier

# Check Python version (requires 3.8+)
python --version
```

### Dependency Conflicts

**Problem**: Dependency version conflicts with other packages.

**Solution**:

```bash
# Use poetry for better dependency resolution
pip install poetry
poetry add lasier

# Or create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install lasier
```

---

## Configuration Problems

### Circuit Breaker Not Triggering

**Problem**: Circuit breaker doesn't seem to be working.

**Checklist**:

1. **Verify exceptions are being caught**:
   ```python
   # BAD - exception not in catch_exceptions
   breaker = CircuitBreaker(
       rule=rule,
       cache=cache,
       failure_exception=ServiceError,
       catch_exceptions=(RequestException,)  # But raising ValueError
   )
   
   # GOOD - include all relevant exceptions
   breaker = CircuitBreaker(
       rule=rule,
       cache=cache,
       failure_exception=ServiceError,
       catch_exceptions=(RequestException, ValueError, Timeout)
   )
   ```

2. **Check cache connectivity**:
   ```python
   # Test cache connection
   try:
       cache.set('test_key', 1, timeout=60)
       assert cache.get('test_key') == 1
       cache.delete('test_key')
       print("Cache is working!")
   except Exception as e:
       print(f"Cache error: {e}")
   ```

3. **Verify rule thresholds**:
   ```python
   # Make sure threshold is reachable
   rule = MaxFailuresRule(
       max_failures=3,  # Try lower values for testing
       failure_cache_key='test_service'
   )
   ```

### Wrong Exception Type Raised

**Problem**: Getting unexpected exception types.

**Solution**:

```python
# Circuit raises failure_exception when open
class CircuitOpenError(Exception):
    pass

breaker = CircuitBreaker(
    rule=rule,
    cache=cache,
    failure_exception=CircuitOpenError,  # This is what gets raised
    catch_exceptions=(RequestException,)  # These are what get caught
)

try:
    with breaker:
        call_service()
except CircuitOpenError:  # Catch the failure_exception
    print("Circuit is open!")
except RequestException:  # This won't be raised, it's caught internally
    print("This won't execute")
```

---

## Circuit Not Opening

### Problem: Circuit Doesn't Open Despite Failures

**Debug Steps**:

1. **Check failure count**:
   ```python
   print(f"Total failures: {breaker.get_total_failures()}")
   print(f"Total requests: {breaker.get_total_requests()}")
   print(f"Circuit open: {breaker.is_circuit_open()}")
   ```

2. **Verify rule logic**:
   ```python
   # For PercentageFailuresRule, ensure enough requests
   rule = PercentageFailuresRule(
       max_failures_percentage=50,
       failure_cache_key='failures',
       min_accepted_requests=100,  # Need 100+ requests first!
       request_cache_key='requests'
   )
   
   # For MaxFailuresRule, check the threshold
   rule = MaxFailuresRule(
       max_failures=5,  # Will open after 5 failures
       failure_cache_key='failures'
   )
   ```

3. **Check cache TTL**:
   ```python
   # Failure count might have expired
   breaker = CircuitBreaker(
       rule=rule,
       cache=cache,
       failure_exception=Error,
       failure_timeout=60  # Failures counted over 60 seconds
   )
   ```

4. **Enable debug logging**:
   ```python
   import logging
   
   logging.basicConfig(level=logging.DEBUG)
   logger = logging.getLogger('lasier')
   logger.setLevel(logging.DEBUG)
   ```

---

## Circuit Not Closing

### Problem: Circuit Stays Open Forever

**Causes and Solutions**:

1. **Cache not expiring**:
   ```python
   # Check circuit timeout
   breaker = CircuitBreaker(
       rule=rule,
       cache=cache,
       failure_exception=Error,
       circuit_timeout=30  # Circuit closes after 30 seconds
   )
   
   # Manually check TTL in Redis
   # redis-cli
   # TTL circuit_my_service
   ```

2. **Continuous failures**:
   ```python
   # Circuit closes but immediately reopens if service still failing
   # Add retry logic with backoff
   
   import time
   
   max_attempts = 3
   for attempt in range(max_attempts):
       try:
           with breaker:
               result = call_service()
           break
       except CircuitOpenError:
           if attempt < max_attempts - 1:
               time.sleep(2 ** attempt)  # Exponential backoff
           else:
               raise
   ```

3. **Manual circuit opening**:
   ```python
   # If you manually opened the circuit
   breaker.open_circuit()
   
   # You need to wait for circuit_timeout or manually close
   # (Lasier doesn't have manual close, wait for timeout)
   ```

---

## Performance Issues

### Slow Response Times

**Problem**: Circuit breaker adds significant latency.

**Solutions**:

1. **Use connection pooling**:
   ```python
   from redis import ConnectionPool, Redis
   
   # Create pool once
   pool = ConnectionPool(
       host='localhost',
       port=6379,
       max_connections=50,
       socket_keepalive=True
   )
   
   # Reuse for all clients
   redis_client = Redis(connection_pool=pool)
   ```

2. **Optimize cache operations**:
   ```python
   # Use pipeline for multiple operations
   pipe = redis_client.pipeline()
   pipe.incr('failures')
   pipe.get('circuit_state')
   results = pipe.execute()
   ```

3. **Use local cache for read-heavy operations**:
   ```python
   from functools import lru_cache
   
   @lru_cache(maxsize=1)
   def is_circuit_open_cached():
       # Cache circuit state check for 1 second
       return breaker.is_circuit_open()
   ```

### High Memory Usage

**Problem**: Redis memory usage growing.

**Solutions**:

1. **Set appropriate TTLs**:
   ```python
   breaker = CircuitBreaker(
       rule=rule,
       cache=cache,
       failure_exception=Error,
       failure_timeout=60,    # Don't set too high
       circuit_timeout=30     # Don't set too high
   )
   ```

2. **Use key expiration**:
   ```python
   # Keys should automatically expire
   # If not, check cache configuration
   redis_client.config_set('maxmemory-policy', 'allkeys-lru')
   ```

3. **Monitor cache size**:
   ```python
   info = redis_client.info('memory')
   print(f"Used memory: {info['used_memory_human']}")
   print(f"Peak memory: {info['used_memory_peak_human']}")
   ```

---

## Cache/Storage Issues

### Redis Connection Errors

**Problem**: Cannot connect to Redis.

**Solutions**:

1. **Verify Redis is running**:
   ```bash
   redis-cli ping
   # Should return: PONG
   ```

2. **Check connection parameters**:
   ```python
   from redis import Redis
   from redis.exceptions import ConnectionError
   
   try:
       redis_client = Redis(
           host='localhost',  # Verify host
           port=6379,         # Verify port
           db=0,
           socket_timeout=5,
           socket_connect_timeout=5
       )
       redis_client.ping()
   except ConnectionError as e:
       print(f"Cannot connect to Redis: {e}")
   ```

3. **Use connection retry**:
   ```python
   from redis import Redis
   from redis.retry import Retry
   from redis.backoff import ExponentialBackoff
   
   redis_client = Redis(
       host='localhost',
       port=6379,
       retry=Retry(ExponentialBackoff(), 3),
       retry_on_timeout=True
   )
   ```

### Django Cache Issues

**Problem**: Circuit breaker not working with Django cache.

**Solutions**:

1. **Verify cache configuration**:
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

2. **Test cache directly**:
   ```python
   from django.core.cache import cache
   
   cache.set('test', 'value', 60)
   assert cache.get('test') == 'value'
   cache.delete('test')
   ```

3. **Use correct adapter**:
   ```python
   from django.core.cache import cache
   from lasier.adapters.caches import DjangoAdapter
   
   # For sync views
   cache_adapter = DjangoAdapter(cache)
   
   # For async views (Django 4.1+)
   from lasier.adapters.caches import DjangoAsyncAdapter
   cache_adapter = DjangoAsyncAdapter(cache)
   ```

---

## Async/Await Issues

### SyntaxError: 'await' outside async function

**Problem**: Using async circuit breaker in sync context.

**Solution**:

```python
# BAD - mixing sync and async
from lasier.circuit_breaker.asyncio import CircuitBreaker

def my_sync_function():
    async with CircuitBreaker(...):  # Error!
        pass

# GOOD - use sync circuit breaker
from lasier.circuit_breaker.sync import CircuitBreaker

def my_sync_function():
    with CircuitBreaker(...):
        pass

# GOOD - use async in async context
from lasier.circuit_breaker.asyncio import CircuitBreaker

async def my_async_function():
    async with CircuitBreaker(...):
        await some_async_call()
```

### RuntimeError: Event loop is closed

**Problem**: Async circuit breaker with closed event loop.

**Solution**:

```python
import asyncio

# GOOD - proper async usage
async def main():
    async with CircuitBreaker(...):
        await async_operation()

# Run it properly
if __name__ == '__main__':
    asyncio.run(main())
```

### Using Wrong Cache Adapter

**Problem**: Sync cache with async circuit breaker.

**Solution**:

```python
# BAD - sync cache with async breaker
from redis import Redis  # Sync Redis
from lasier.circuit_breaker.asyncio import CircuitBreaker

async def bad_example():
    cache = RedisAdapter(Redis())  # Sync!
    async with CircuitBreaker(cache=cache, ...):  # Won't work properly
        pass

# GOOD - async cache with async breaker
from redis.asyncio import Redis  # Async Redis
from lasier.circuit_breaker.asyncio import CircuitBreaker

async def good_example():
    cache = RedisAdapter(Redis())  # Async!
    async with CircuitBreaker(cache=cache, ...):
        pass
```

---

## Testing Issues

### Tests Failing Intermittently

**Problem**: Inconsistent test results.

**Solutions**:

1. **Use fake cache**:
   ```python
   import pytest
   from fakeredis import FakeRedis
   from lasier.adapters.caches import RedisAdapter
   
   @pytest.fixture
   def cache():
       fake_redis = FakeRedis(decode_responses=False)
       yield RedisAdapter(fake_redis)
       fake_redis.flushdb()  # Clean up
   ```

2. **Reset circuit state between tests**:
   ```python
   @pytest.fixture(autouse=True)
   def reset_circuit():
       cache.flushdb()  # Clear all keys
       yield
       cache.flushdb()
   ```

3. **Use fixed timeouts in tests**:
   ```python
   # Use short, fixed timeouts in tests
   breaker = CircuitBreaker(
       rule=rule,
       cache=cache,
       failure_exception=Error,
       failure_timeout=1,  # 1 second for tests
       circuit_timeout=1    # 1 second for tests
   )
   ```

### Mock Not Working

**Problem**: Mocking circuit breaker in tests.

**Solution**:

```python
from unittest.mock import patch, MagicMock

def test_with_mock():
    # Mock the circuit breaker
    with patch('myapp.services.circuit_breaker') as mock_breaker:
        mock_breaker.is_circuit_open.return_value = False
        
        # Your test code
        result = my_function()
        assert result is not None

# Or use a test double
class FakeCircuitBreaker:
    def __init__(self, should_open=False):
        self.should_open = should_open
    
    def __enter__(self):
        if self.should_open:
            raise CircuitOpenError()
        return self
    
    def __exit__(self, *args):
        pass

def test_with_fake():
    fake_breaker = FakeCircuitBreaker(should_open=True)
    
    with pytest.raises(CircuitOpenError):
        with fake_breaker:
            call_service()
```

---

## Common Errors

### TypeError: __init__() missing required argument

**Error**: `TypeError: __init__() missing 1 required positional argument: 'failure_cache_key'`

**Solution**:

```python
# BAD - missing required argument
rule = MaxFailuresRule(max_failures=5)

# GOOD - include all required arguments
rule = MaxFailuresRule(
    max_failures=5,
    failure_cache_key='my_service'  # Required!
)
```

### AttributeError: 'NoneType' object has no attribute 'get'

**Error**: Cache is None or not properly initialized.

**Solution**:

```python
# Check cache initialization
assert cache is not None
assert hasattr(cache, 'get')
assert hasattr(cache, 'set')

# Verify adapter is used
from lasier.adapters.caches import RedisAdapter
cache = RedisAdapter(redis_client)  # Don't forget the adapter!
```

### ValueError: invalid literal for int() with base 10

**Error**: Cache returning non-integer values.

**Solution**:

```python
# Make sure cache stores integers
cache.set('test_key', 1, timeout=60)  # Not '1' (string)

# Or ensure your custom adapter converts properly
class MyAdapter:
    def get(self, key: str) -> Optional[int]:
        value = self.cache.get(key)
        if value is not None:
            return int(value)  # Convert to int
        return None
```

---

## Debug Checklist

When troubleshooting, go through this checklist:

- [ ] Python version is 3.8 or higher
- [ ] Lasier is installed correctly
- [ ] Cache backend (Redis/Django/aiocache) is running and accessible
- [ ] Cache adapter matches the backend (RedisAdapter for redis-py, etc.)
- [ ] Rule thresholds are configured correctly
- [ ] Exceptions are in the `catch_exceptions` tuple
- [ ] Circuit timeout and failure timeout are set appropriately
- [ ] Logging is enabled to see circuit breaker events
- [ ] Cache keys are unique per service
- [ ] Sync/async context matches circuit breaker type

---

## Getting Help

If you're still stuck:

1. **Enable debug logging**:
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

2. **Check GitHub Issues**: [https://github.com/luizalabs/lasier/issues](https://github.com/luizalabs/lasier/issues)

3. **Create a minimal reproducible example**:
   ```python
   from redis import Redis
   from lasier.adapters.caches import RedisAdapter
   from lasier.circuit_breaker.rules import MaxFailuresRule
   from lasier.circuit_breaker.sync import CircuitBreaker
   
   # Minimal example that demonstrates the issue
   redis_client = Redis(host='localhost', port=6379)
   cache = RedisAdapter(redis_client)
   rule = MaxFailuresRule(max_failures=3, failure_cache_key='test')
   breaker = CircuitBreaker(rule=rule, cache=cache, failure_exception=Exception)
   
   # Show the problem
   with breaker:
       pass
   ```

4. **Include version information**:
   ```python
   import lasier
   import redis
   import sys
   
   print(f"Python: {sys.version}")
   print(f"Lasier: {lasier.__version__}")
   print(f"Redis: {redis.__version__}")
   ```

5. **Open an issue** with:
   - Description of the problem
   - Minimal reproducible example
   - Expected vs actual behavior
   - Version information
   - Error messages and stack traces
