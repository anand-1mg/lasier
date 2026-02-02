"""Cache adapters for circuit breaker storage.

This module exports adapters for various cache backends:

- RedisAdapter: For redis-py library
- DjangoAdapter: For Django's sync cache framework
- DjangoAsyncAdapter: For Django's async cache framework (Django 4.1+)
- AiocacheAdapter: For aiocache library

Example:
    >>> from lasier.adapters.caches import RedisAdapter
    >>> from redis import Redis
    >>> 
    >>> redis_client = Redis(host='localhost', port=6379)
    >>> adapter = RedisAdapter(redis_client)
"""
from .aiocache import Adapter as AiocacheAdapter  # noqa
from .django import Adapter as DjangoAdapter  # noqa
from .django import AdapterAsync as DjangoAsyncAdapter  # noqa
from .redis import Adapter as RedisAdapter  # noqa

