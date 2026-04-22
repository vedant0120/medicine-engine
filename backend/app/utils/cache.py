"""Redis cache decorator with configurable TTL."""
import hashlib
import json
import logging
from functools import wraps

import redis.asyncio as redis

from app.config import settings

logger = logging.getLogger(__name__)

_redis: redis.Redis | None = None


async def get_redis() -> redis.Redis:
    global _redis
    if _redis is None:
        _redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


def _hash_args(args, kwargs) -> str:
    key = json.dumps({"a": str(args), "k": str(sorted(kwargs.items()))}, sort_keys=True)
    return hashlib.md5(key.encode()).hexdigest()


def cached(prefix: str, ttl: int = 300):
    """Cache decorator. Caches function return value in Redis."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                r = await get_redis()
                cache_key = f"{prefix}:{_hash_args(args, kwargs)}"
                cached_value = await r.get(cache_key)
                if cached_value:
                    return json.loads(cached_value)
            except Exception:
                logger.debug("Cache miss (redis error) for %s", prefix)
                return await func(*args, **kwargs)

            result = await func(*args, **kwargs)
            try:
                await r.setex(cache_key, ttl, json.dumps(result, default=str))
            except Exception:
                logger.debug("Cache set failed for %s", prefix)
            return result
        return wrapper
    return decorator
