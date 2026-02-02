"""Adapters for various cache backends.

This package provides adapters that allow Lasier circuit breakers to work
with different cache/storage backends. Each adapter wraps the backend's
client to provide a consistent interface.

Subpackages:
    caches: Cache backend adapters (Redis, Django, aiocache)
"""
