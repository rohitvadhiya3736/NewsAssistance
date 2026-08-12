"""
Redis connection pool + a small async cache helper used across services to
avoid hammering rate-limited third-party APIs.
"""
import json
from typing import Any

from redis import asyncio as aioredis

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

_redis_pool: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = aioredis.from_url(
            settings.redis_url, encoding="utf-8", decode_responses=True
        )
    return _redis_pool


async def close_redis() -> None:
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.close()
        _redis_pool = None


class RedisCache:
    """Thin async cache wrapper with JSON (de)serialization and safe fallbacks.

    All methods swallow connection errors and log a warning instead of
    raising, so a Redis outage degrades performance (no caching) rather than
    taking the API down.
    """

    def __init__(self, namespace: str):
        self.namespace = namespace

    def _key(self, key: str) -> str:
        return f"{self.namespace}:{key}"

    async def get(self, key: str) -> Any | None:
        try:
            redis = get_redis()
            raw = await redis.get(self._key(key))
            return json.loads(raw) if raw is not None else None
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis GET failed for %s: %s", key, exc)
            return None

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        try:
            redis = get_redis()
            await redis.set(self._key(key), json.dumps(value, default=str), ex=ttl_seconds)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis SET failed for %s: %s", key, exc)

    async def delete(self, key: str) -> None:
        try:
            redis = get_redis()
            await redis.delete(self._key(key))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis DELETE failed for %s: %s", key, exc)
