# Advanced Usage

This guide covers advanced patterns and real-world use cases for Lasier circuit breakers.

## Table of Contents

- [Microservices Architecture](#microservices-architecture)
- [Async Web Applications](#async-web-applications)
- [Retry Strategies](#retry-strategies)
- [Fallback Patterns](#fallback-patterns)
- [Monitoring and Observability](#monitoring-and-observability)
- [Performance Optimization](#performance-optimization)
- [Testing Strategies](#testing-strategies)
- [Common Patterns](#common-patterns)

---

## Microservices Architecture

### Service-to-Service Communication

Protect all external service calls with circuit breakers:

```python
from typing import Dict, Optional
from redis import Redis
from lasier.adapters.caches import RedisAdapter
from lasier.circuit_breaker.rules import PercentageFailuresRule
from lasier.circuit_breaker.sync import circuit_breaker
import requests

class ServiceClient:
    """Base class for service clients with circuit breaker."""
    
    def __init__(
        self,
        service_name: str,
        base_url: str,
        redis_client: Redis,
        max_failures_percentage: int = 50,
        min_requests: int = 10
    ):
        self.service_name = service_name
        self.base_url = base_url
        self.cache = RedisAdapter(redis_client)
        
        self.rule = PercentageFailuresRule(
            max_failures_percentage=max_failures_percentage,
            failure_cache_key=f'{service_name}_failures',
            min_accepted_requests=min_requests,
            request_cache_key=f'{service_name}_requests'
        )
        
        self.breaker = circuit_breaker(
            rule=self.rule,
            cache=self.cache,
            failure_exception=ServiceUnavailableError,
            catch_exceptions=(
                requests.RequestException,
                requests.Timeout,
                requests.ConnectionError
            ),
            failure_timeout=60,
            circuit_timeout=30
        )
    
    def get(self, endpoint: str, **kwargs) -> Dict:
        """Make GET request with circuit breaker protection."""
        @self.breaker
        def _get():
            url = f"{self.base_url}/{endpoint.lstrip('/')}"
            response = requests.get(url, timeout=5, **kwargs)
            response.raise_for_status()
            return response.json()
        
        return _get()
    
    def post(self, endpoint: str, data: Dict, **kwargs) -> Dict:
        """Make POST request with circuit breaker protection."""
        @self.breaker
        def _post():
            url = f"{self.base_url}/{endpoint.lstrip('/')}"
            response = requests.post(url, json=data, timeout=5, **kwargs)
            response.raise_for_status()
            return response.json()
        
        return _post()

# Usage
redis_client = Redis(host='localhost', port=6379)

payment_service = ServiceClient(
    service_name='payment',
    base_url='https://payment-api.example.com',
    redis_client=redis_client
)

inventory_service = ServiceClient(
    service_name='inventory',
    base_url='https://inventory-api.example.com',
    redis_client=redis_client
)

try:
    payment_result = payment_service.post('/charge', {
        'amount': 99.99,
        'customer_id': 'cust_123'
    })
    
    inventory_result = inventory_service.post('/reserve', {
        'product_id': 'prod_456',
        'quantity': 1
    })
except ServiceUnavailableError as e:
    # Handle circuit open
    log_error(f"Service unavailable: {e}")
    return error_response()
```

### API Gateway Pattern

Implement circuit breakers in an API gateway:

```python
from flask import Flask, jsonify, request
from lasier.circuit_breaker.sync import circuit_breaker

app = Flask(__name__)

# Setup circuit breakers for each backend service
services = {
    'users': ServiceClient('users', 'http://users-service:8001', redis_client),
    'orders': ServiceClient('orders', 'http://orders-service:8002', redis_client),
    'products': ServiceClient('products', 'http://products-service:8003', redis_client)
}

@app.route('/api/users/<user_id>')
def get_user(user_id):
    try:
        user = services['users'].get(f'/users/{user_id}')
        return jsonify(user)
    except ServiceUnavailableError:
        return jsonify({'error': 'User service temporarily unavailable'}), 503

@app.route('/api/orders', methods=['POST'])
def create_order():
    try:
        order_data = request.get_json()
        order = services['orders'].post('/orders', order_data)
        return jsonify(order), 201
    except ServiceUnavailableError:
        return jsonify({'error': 'Order service temporarily unavailable'}), 503

@app.route('/health')
def health():
    """Health check endpoint with circuit status."""
    status = {
        service: not breaker.is_circuit_open()
        for service, breaker in services.items()
    }
    
    all_healthy = all(status.values())
    return jsonify({
        'status': 'healthy' if all_healthy else 'degraded',
        'services': status
    }), 200 if all_healthy else 503
```

---

## Async Web Applications

### FastAPI Integration

```python
from fastapi import FastAPI, HTTPException
from redis.asyncio import Redis
from lasier.adapters.caches import RedisAdapter
from lasier.circuit_breaker.asyncio import circuit_breaker
from lasier.circuit_breaker.rules import MaxFailuresRule
import httpx

app = FastAPI()

# Setup
redis_client = Redis(host='localhost', port=6379, decode_responses=False)
cache = RedisAdapter(redis_client)

rule = MaxFailuresRule(
    max_failures=5,
    failure_cache_key='external_api_failures'
)

class ExternalAPIError(Exception):
    pass

@circuit_breaker(
    rule=rule,
    cache=cache,
    failure_exception=ExternalAPIError,
    catch_exceptions=(httpx.HTTPError, httpx.TimeoutException)
)
async def fetch_external_data(resource_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f'https://api.example.com/resource/{resource_id}',
            timeout=5.0
        )
        response.raise_for_status()
        return response.json()

@app.get('/api/resource/{resource_id}')
async def get_resource(resource_id: str):
    try:
        data = await fetch_external_data(resource_id)
        return data
    except ExternalAPIError:
        raise HTTPException(
            status_code=503,
            detail='External service temporarily unavailable'
        )

@app.on_event('shutdown')
async def shutdown():
    await redis_client.close()
```

### Async Background Tasks

```python
import asyncio
from lasier.circuit_breaker.asyncio import CircuitBreaker

async def process_queue_with_circuit_breaker():
    """Process queue items with circuit breaker protection."""
    
    while True:
        try:
            async with CircuitBreaker(
                rule=rule,
                cache=cache,
                failure_exception=ProcessingError
            ):
                item = await queue.get()
                await process_item(item)
                await queue.task_done()
        
        except ProcessingError:
            # Circuit is open, wait before retrying
            await asyncio.sleep(30)
        
        except Exception as e:
            # Log unexpected errors
            logger.error(f"Unexpected error: {e}")
            await asyncio.sleep(1)
```

---

## Retry Strategies

### Exponential Backoff with Circuit Breaker

```python
import time
from typing import Callable, TypeVar, Any

T = TypeVar('T')

def retry_with_exponential_backoff(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0
) -> T:
    """Retry function with exponential backoff."""
    
    for attempt in range(max_retries):
        try:
            return func()
        
        except CircuitOpenError:
            # Circuit is open, don't retry immediately
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)
            else:
                raise
        
        except Exception as e:
            # Other errors
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)
            else:
                raise

# Usage
def call_api():
    with circuit_breaker:
        return requests.get('https://api.example.com/data')

result = retry_with_exponential_backoff(call_api, max_retries=3)
```

### Jittered Retry

```python
import random
import time

def retry_with_jitter(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    jitter_range: float = 0.5
) -> T:
    """Retry with jittered delays to prevent thundering herd."""
    
    for attempt in range(max_retries):
        try:
            return func()
        
        except (CircuitOpenError, RequestException) as e:
            if attempt < max_retries - 1:
                # Add random jitter to prevent all clients retrying simultaneously
                jitter = random.uniform(-jitter_range, jitter_range)
                delay = (base_delay * (2 ** attempt)) + jitter
                time.sleep(max(0, delay))
            else:
                raise
```

---

## Fallback Patterns

### Cache Fallback

```python
from typing import Optional
import json

class CachedServiceClient:
    """Service client with cache fallback."""
    
    def __init__(self, service_client: ServiceClient, cache_ttl: int = 3600):
        self.service = service_client
        self.cache_ttl = cache_ttl
    
    def get_with_fallback(self, endpoint: str, cache_key: str) -> Dict:
        """Try service, fall back to cache if circuit is open."""
        
        try:
            # Try to get fresh data
            data = self.service.get(endpoint)
            
            # Cache the successful response
            self.cache.set(
                f'fallback:{cache_key}',
                json.dumps(data),
                timeout=self.cache_ttl
            )
            
            return data
        
        except ServiceUnavailableError:
            # Circuit is open, try cache
            cached_data = self.cache.get(f'fallback:{cache_key}')
            
            if cached_data:
                return json.loads(cached_data)
            
            # No cached data available
            raise

# Usage
client = CachedServiceClient(payment_service)

try:
    user_data = client.get_with_fallback(
        endpoint='/users/123',
        cache_key='user_123'
    )
except ServiceUnavailableError:
    # Even cache failed, use default
    user_data = get_default_user_data()
```

### Default Value Fallback

```python
def get_recommendations(user_id: int) -> List[str]:
    """Get personalized recommendations with fallback to popular items."""
    
    try:
        with circuit_breaker:
            return fetch_personalized_recommendations(user_id)
    
    except CircuitOpenError:
        # Fallback to popular items
        logger.info(f"Using popular items fallback for user {user_id}")
        return get_popular_items()

def get_user_profile(user_id: int) -> Dict:
    """Get user profile with default fallback."""
    
    try:
        with circuit_breaker:
            return fetch_user_from_service(user_id)
    
    except CircuitOpenError:
        # Return minimal profile
        return {
            'id': user_id,
            'name': 'User',
            'status': 'limited_profile'
        }
```

---

## Monitoring and Observability

### Custom Metrics

```python
from prometheus_client import Counter, Gauge, Histogram
import logging

# Prometheus metrics
circuit_open_total = Counter(
    'circuit_breaker_open_total',
    'Total number of times circuit has opened',
    ['service']
)

circuit_failures_total = Counter(
    'circuit_breaker_failures_total',
    'Total number of failures',
    ['service']
)

circuit_state = Gauge(
    'circuit_breaker_state',
    'Current circuit state (0=closed, 1=open)',
    ['service']
)

request_duration = Histogram(
    'circuit_breaker_request_duration_seconds',
    'Request duration',
    ['service']
)

class MonitoredCircuitBreaker:
    """Circuit breaker with metrics collection."""
    
    def __init__(self, service_name: str, breaker: CircuitBreaker):
        self.service_name = service_name
        self.breaker = breaker
    
    def __enter__(self):
        self.start_time = time.time()
        
        # Update circuit state metric
        circuit_state.labels(service=self.service_name).set(
            1 if self.breaker.is_circuit_open() else 0
        )
        
        return self.breaker.__enter__()
    
    def __exit__(self, exc_type, exc_value, traceback):
        duration = time.time() - self.start_time
        request_duration.labels(service=self.service_name).observe(duration)
        
        if exc_type is not None:
            circuit_failures_total.labels(service=self.service_name).inc()
        
        result = self.breaker.__exit__(exc_type, exc_value, traceback)
        
        if self.breaker.is_circuit_open():
            circuit_open_total.labels(service=self.service_name).inc()
            circuit_state.labels(service=self.service_name).set(1)
        
        return result

# Usage
monitored_breaker = MonitoredCircuitBreaker('payment_service', breaker)

with monitored_breaker:
    process_payment()
```

### Structured Logging

```python
import logging
import json
from datetime import datetime

class CircuitBreakerLogger:
    """Structured logging for circuit breaker events."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = logging.getLogger(f'circuit_breaker.{service_name}')
    
    def log_event(self, event_type: str, **kwargs):
        """Log circuit breaker event with structured data."""
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'service': self.service_name,
            'event_type': event_type,
            **kwargs
        }
        
        self.logger.info(json.dumps(log_data))
    
    def log_circuit_opened(self, total_failures: int, total_requests: int):
        self.log_event(
            'circuit_opened',
            total_failures=total_failures,
            total_requests=total_requests
        )
    
    def log_circuit_closed(self):
        self.log_event('circuit_closed')
    
    def log_failure(self, error_type: str, error_message: str):
        self.log_event(
            'failure',
            error_type=error_type,
            error_message=error_message
        )
```

---

## Performance Optimization

### Connection Pooling

```python
from redis import ConnectionPool, Redis

# Create connection pool (do this once at startup)
redis_pool = ConnectionPool(
    host='localhost',
    port=6379,
    db=0,
    max_connections=50,
    socket_keepalive=True,
    socket_timeout=5
)

# Reuse pool for all circuit breakers
redis_client = Redis(connection_pool=redis_pool)
cache = RedisAdapter(redis_client)

# Share cache adapter across multiple breakers
breaker1 = CircuitBreaker(rule=rule1, cache=cache, ...)
breaker2 = CircuitBreaker(rule=rule2, cache=cache, ...)
```

### Batch Operations

```python
async def process_batch_with_circuit_breaker(items: List[Any]):
    """Process items in batch with circuit breaker."""
    
    async with CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=BatchProcessingError
    ):
        # Process all items in one protected block
        results = await asyncio.gather(*[
            process_item(item) for item in items
        ])
        return results
```

---

## Testing Strategies

### Unit Testing Circuit Breakers

```python
import pytest
from fakeredis import FakeRedis

@pytest.fixture
def cache():
    """Fixture providing a fake Redis cache."""
    fake_redis = FakeRedis(decode_responses=False)
    return RedisAdapter(fake_redis)

@pytest.fixture
def rule():
    """Fixture providing a test rule."""
    return MaxFailuresRule(
        max_failures=3,
        failure_cache_key='test_service'
    )

def test_circuit_opens_after_max_failures(cache, rule):
    """Test that circuit opens after reaching max failures."""
    breaker = CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=TestException,
        catch_exceptions=(ValueError,)
    )
    
    # Trigger failures
    for _ in range(3):
        with pytest.raises(ValueError):
            with breaker:
                raise ValueError("Test error")
    
    # Circuit should be open
    assert breaker.is_circuit_open()
    
    # Next attempt should fail immediately
    with pytest.raises(TestException):
        with breaker:
            pass  # Should fail before executing

def test_circuit_closes_after_timeout(cache, rule):
    """Test that circuit closes after timeout."""
    breaker = CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=TestException,
        circuit_timeout=1  # 1 second
    )
    
    # Open the circuit
    breaker.open_circuit()
    assert breaker.is_circuit_open()
    
    # Wait for timeout
    time.sleep(2)
    
    # Circuit should be closed
    assert not breaker.is_circuit_open()
```

### Integration Testing

```python
import pytest
import docker

@pytest.fixture(scope='session')
def redis_container():
    """Fixture providing a Redis container for integration tests."""
    client = docker.from_env()
    
    container = client.containers.run(
        'redis:6-alpine',
        detach=True,
        ports={'6379/tcp': 6379},
        remove=True
    )
    
    # Wait for Redis to be ready
    time.sleep(2)
    
    yield container
    
    container.stop()

def test_circuit_breaker_with_real_redis(redis_container):
    """Integration test with real Redis."""
    redis_client = Redis(host='localhost', port=6379)
    cache = RedisAdapter(redis_client)
    
    rule = MaxFailuresRule(max_failures=3, failure_cache_key='integration_test')
    breaker = CircuitBreaker(
        rule=rule,
        cache=cache,
        failure_exception=TestException
    )
    
    # Test circuit breaker behavior
    # ...
```

---

## Common Patterns

### Graceful Degradation

```python
def get_user_dashboard(user_id: int) -> Dict:
    """Get user dashboard with graceful degradation."""
    
    dashboard = {'user_id': user_id}
    
    # Try to get each component, but continue if any fail
    try:
        with profile_circuit_breaker:
            dashboard['profile'] = get_user_profile(user_id)
    except CircuitOpenError:
        dashboard['profile'] = {'status': 'unavailable'}
    
    try:
        with orders_circuit_breaker:
            dashboard['recent_orders'] = get_recent_orders(user_id)
    except CircuitOpenError:
        dashboard['recent_orders'] = []
    
    try:
        with recommendations_circuit_breaker:
            dashboard['recommendations'] = get_recommendations(user_id)
    except CircuitOpenError:
        dashboard['recommendations'] = get_default_recommendations()
    
    return dashboard
```

### Circuit Breaker Factory

```python
from dataclasses import dataclass
from typing import Dict

@dataclass
class CircuitBreakerConfig:
    max_failures: int = 5
    failure_timeout: int = 60
    circuit_timeout: int = 30
    catch_exceptions: tuple = (Exception,)

class CircuitBreakerFactory:
    """Factory for creating circuit breakers with consistent configuration."""
    
    def __init__(self, redis_client: Redis, default_config: CircuitBreakerConfig):
        self.cache = RedisAdapter(redis_client)
        self.default_config = default_config
        self._breakers: Dict[str, CircuitBreaker] = {}
    
    def create(
        self,
        service_name: str,
        config: Optional[CircuitBreakerConfig] = None
    ) -> CircuitBreaker:
        """Create or retrieve a circuit breaker for a service."""
        
        if service_name in self._breakers:
            return self._breakers[service_name]
        
        cfg = config or self.default_config
        
        rule = MaxFailuresRule(
            max_failures=cfg.max_failures,
            failure_cache_key=f'{service_name}_failures'
        )
        
        breaker = CircuitBreaker(
            rule=rule,
            cache=self.cache,
            failure_exception=ServiceUnavailableError,
            failure_timeout=cfg.failure_timeout,
            circuit_timeout=cfg.circuit_timeout,
            catch_exceptions=cfg.catch_exceptions
        )
        
        self._breakers[service_name] = breaker
        return breaker

# Usage
factory = CircuitBreakerFactory(
    redis_client=Redis(host='localhost'),
    default_config=CircuitBreakerConfig()
)

payment_breaker = factory.create('payment_service')
inventory_breaker = factory.create('inventory_service')
```

---

For more examples, see the [examples/](../examples/) directory in the repository.
