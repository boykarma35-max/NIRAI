"""
Rate Limiting and Caching

This module provides rate limiting, caching, and request deduplication.
"""

import asyncio
import hashlib
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from app.config import get_logger

logger = get_logger(__name__)


@dataclass
class RateLimit:
    """Rate limit configuration."""
    requests: int  # Max requests
    window: int  # Window in seconds


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""
    allowed: bool
    remaining: int
    reset_at: datetime
    retry_after: Optional[int] = None
    limit: int = 0


@dataclass
class CacheEntry:
    """Cached item with expiration."""
    value: Any
    created_at: datetime
    expires_at: datetime
    
    @property
    def is_expired(self) -> bool:
        return datetime.utcnow() > self.expires_at


class TokenBucket:
    """Token bucket rate limiter for smooth rate limiting."""
    
    def __init__(
        self,
        rate: float,  # Tokens per second
        capacity: int,  # Max tokens
        initial_tokens: Optional[int] = None
    ):
        self.rate = rate
        self.capacity = capacity
        self.tokens = initial_tokens if initial_tokens is not None else capacity
        self.last_update = datetime.utcnow()
        self._lock = asyncio.Lock()
    
    async def consume(self, tokens: int = 1) -> Tuple[bool, float]:
        """Consume tokens from the bucket.
        
        Returns:
            Tuple of (allowed, wait_time)
        """
        async with self._lock:
            now = datetime.utcnow()
            elapsed = (now - self.last_update).total_seconds()
            
            # Add new tokens
            new_tokens = elapsed * self.rate
            self.tokens = min(self.capacity, self.tokens + new_tokens)
            self.last_update = now
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True, 0.0
            
            # Not enough tokens, calculate wait time
            needed = tokens - self.tokens
            wait_time = needed / self.rate
            return False, wait_time
    
    def get_remaining(self) -> float:
        """Get remaining tokens."""
        now = datetime.utcnow()
        elapsed = (now - self.last_update).total_seconds()
        tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        return tokens


class SlidingWindowCounter:
    """Sliding window rate limiter for request counting."""
    
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: deque[datetime] = deque()
    
    def is_allowed(self) -> Tuple[bool, int]:
        """Check if a request is allowed.
        
        Returns:
            Tuple of (allowed, remaining)
        """
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.window_seconds)
        
        # Remove old requests outside window
        while self.requests and self.requests[0] < cutoff:
            self.requests.popleft()
        
        # Check limit
        if len(self.requests) >= self.max_requests:
            oldest = self.requests[0]
            retry_after = int((oldest + timedelta(seconds=self.window_seconds) - now).total_seconds())
            return False, 0
        
        # Add new request
        self.requests.append(now)
        remaining = self.max_requests - len(self.requests)
        return True, remaining
    
    def get_remaining(self) -> int:
        """Get remaining requests in window."""
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.window_seconds)
        self.requests = deque(t for t in self.requests if t >= cutoff)
        return max(0, self.max_requests - len(self.requests))


class RateLimiter:
    """Multi-level rate limiter for API requests."""
    
    # Default rate limits per model
    DEFAULT_LIMITS: Dict[str, RateLimit] = {
        "gemini": RateLimit(requests=30, window=60),  # 30 req/min
        "banana": RateLimit(requests=60, window=60),  # 60 req/min
        "sora": RateLimit(requests=20, window=60),    # 20 req/min
        "veo": RateLimit(requests=25, window=60),     # 25 req/min
        "default": RateLimit(requests=50, window=60), # 50 req/min
    }
    
    def __init__(self):
        self._buckets: Dict[str, SlidingWindowCounter] = {}
        self._global_limit = SlidingWindowCounter(100, 60)  # 100 req/min global
    
    def get_limiter(self, model_name: str) -> SlidingWindowCounter:
        """Get or create a limiter for a model."""
        if model_name not in self._buckets:
            limit = self.DEFAULT_LIMITS.get(model_name, self.DEFAULT_LIMITS["default"])
            self._buckets[model_name] = SlidingWindowCounter(limit.requests, limit.window)
        return self._buckets[model_name]
    
    def check(self, model_name: str) -> RateLimitResult:
        """Check if a request is allowed."""
        # Global check first
        allowed, remaining = self._global_limit.is_allowed()
        if not allowed:
            return RateLimitResult(
                allowed=False,
                remaining=0,
                reset_at=datetime.utcnow() + timedelta(seconds=60),
                retry_after=60,
                limit=self._global_limit.max_requests
            )
        
        # Model-specific check
        limiter = self.get_limiter(model_name)
        allowed, remaining = limiter.is_allowed()
        
        if not allowed:
            return RateLimitResult(
                allowed=False,
                remaining=0,
                reset_at=datetime.utcnow() + timedelta(seconds=60),
                retry_after=60,
                limit=limiter.max_requests
            )
        
        return RateLimitResult(
            allowed=True,
            remaining=remaining,
            reset_at=datetime.utcnow() + timedelta(seconds=60),
            limit=limiter.max_requests
        )
    
    def is_allowed(self, model_name: str) -> bool:
        """Quick check if a request is allowed."""
        result = self.check(model_name)
        return result.allowed
    
    def wait_if_needed(self, model_name: str, max_wait: float = 10.0) -> float:
        """Wait if rate limited, return wait time."""
        limiter = self.get_limiter(model_name)
        allowed, remaining = limiter.is_allowed()
        
        if not allowed:
            # Calculate wait time
            limiter.requests[0] if limiter.requests else datetime.utcnow()
            wait_time = min(max_wait, 1.0)  # Default wait
            time.sleep(min(wait_time, max_wait))
            return wait_time
        
        return 0.0
    
    def get_status(self) -> Dict[str, Any]:
        """Get rate limit status for all models."""
        return {
            name: {
                "remaining": limiter.get_remaining(),
                "limit": limiter.max_requests,
                "window": limiter.window_seconds,
            }
            for name, limiter in self._buckets.items()
        }


class RequestCache:
    """Cache for API responses and generated content."""
    
    def __init__(self, default_ttl: int = 3600):  # 1 hour default
        self._cache: Dict[str, CacheEntry] = {}
        self._pending: Dict[str, asyncio.Future] = {}
        self._default_ttl = default_ttl
        self._lock = asyncio.Lock()
    
    def _make_key(self, key: str) -> str:
        """Create a cache key."""
        return hashlib.md5(key.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get a cached value."""
        cache_key = self._make_key(key)
        
        if cache_key in self._cache:
            entry = self._cache[cache_key]
            if not entry.is_expired:
                logger.debug(f"Cache hit: {key}")
                return entry.value
            else:
                del self._cache[cache_key]
        
        return None
    
    async def aget(self, key: str) -> Optional[Any]:
        """Async get a cached value."""
        async with self._lock:
            return self.get(key)
    
    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> None:
        """Set a cached value."""
        cache_key = self._make_key(key)
        ttl = ttl or self._default_ttl
        
        self._cache[cache_key] = CacheEntry(
            value=value,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(seconds=ttl)
        )
        logger.debug(f"Cached: {key} (TTL: {ttl}s)")
    
    async def aset(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> None:
        """Async set a cached value."""
        async with self._lock:
            self.set(key, value, ttl)
    
    def delete(self, key: str) -> bool:
        """Delete a cached value."""
        cache_key = self._make_key(key)
        if cache_key in self._cache:
            del self._cache[cache_key]
            return True
        return False
    
    def clear(self) -> None:
        """Clear all cached values."""
        self._cache.clear()
    
    def cleanup_expired(self) -> int:
        """Remove expired entries."""
        expired_keys = [
            k for k, v in self._cache.items() if v.is_expired
        ]
        for k in expired_keys:
            del self._cache[k]
        
        return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        now = datetime.utcnow()
        active = sum(1 for v in self._cache.values() if not v.is_expired)
        expired = sum(1 for v in self._cache.values() if v.is_expired)
        
        return {
            "total_entries": len(self._cache),
            "active_entries": active,
            "expired_entries": expired,
            "pending_requests": len(self._pending),
        }


class Deduplicator:
    """Request deduplication for identical API calls."""
    
    def __init__(self):
        self._pending: Dict[str, asyncio.Future] = {}
        self._completed: Dict[str, Tuple[Any, datetime]] = {}
        self._lock = asyncio.Lock()
    
    def _make_key(self, request_data: Dict[str, Any]) -> str:
        """Create a key from request data."""
        # Sort keys for consistent hashing
        sorted_data = json.dumps(request_data, sort_keys=True)
        return hashlib.md5(sorted_data.encode()).hexdigest()
    
    async def get_or_create(
        self,
        request_data: Dict[str, Any],
        creator_func: callable
    ) -> Any:
        """Get result from cache or create new.
        
        If the same request is already in progress, waits for that result.
        """
        key = self._make_key(request_data)
        
        async with self._lock:
            # Check completed
            if key in self._completed:
                result, timestamp = self._completed[key]
                if (datetime.utcnow() - timestamp).total_seconds() < 60:  # 1 min cache
                    return result
                del self._completed[key]
            
            # Check pending
            if key in self._pending:
                return await self._pending[key]
            
            # Create new task
            loop = asyncio.get_event_loop()
            future = loop.create_future()
            self._pending[key] = future
            
            try:
                result = await creator_func()
                future.set_result(result)
                self._completed[key] = (result, datetime.utcnow())
                return result
            finally:
                self._pending.pop(key, None)
                if not future.done():
                    future.cancel()


# Global instances
rate_limiter = RateLimiter()
request_cache = RequestCache()
deduplicator = Deduplicator()
