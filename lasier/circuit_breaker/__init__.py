"""Circuit Breaker implementations.

This package provides both synchronous and asynchronous implementations
of the Circuit Breaker pattern.

Modules:
    sync: Synchronous circuit breaker (lasier.circuit_breaker.sync)
    asyncio: Asynchronous circuit breaker (lasier.circuit_breaker.asyncio)
    rules: Rules for determining when to open circuits

Example:
    Synchronous:
        >>> from lasier.circuit_breaker.sync import CircuitBreaker
    
    Asynchronous:
        >>> from lasier.circuit_breaker.asyncio import CircuitBreaker
"""
