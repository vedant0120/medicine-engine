"""Redis-based sliding window rate limiter."""
import time
import logging

from app.utils.cache import get_redis

logger = logging.getLogger(__name__)


async def check_rate_limit(key: str, limit: int, window: int) -> bool:
    """Sliding window rate limiter. Returns True if under limit."""
    try:
        r = await get_redis()
        now = time.time()
        pipe = r.pipeline()
        pipe.zremrangebyscore(key, 0, now - window)
        pipe.zadd(key, {str(now): now})
        pipe.zcard(key)
        pipe.expire(key, window)
        results = await pipe.execute()
        count = results[2]
        return count <= limit
    except Exception:
        logger.debug("Rate limit check failed, allowing request")
        return True
