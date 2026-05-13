import json
from typing import Any

import redis.asyncio as aioredis

from src.conf.config import settings

_redis_client: aioredis.Redis | None = None

USER_CACHE_TTL = 900  # 15 minutes


async def get_redis() -> aioredis.Redis:
    """Return the shared async Redis client, creating it on first call."""
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


async def cache_set(key: str, value: Any, ttl: int = USER_CACHE_TTL) -> None:
    """Serialize *value* to JSON and store it in Redis under *key* with given TTL."""
    client = await get_redis()
    await client.setex(key, ttl, json.dumps(value))


async def cache_get(key: str) -> Any | None:
    """Retrieve a JSON-encoded value from Redis; return ``None`` if key is absent."""
    client = await get_redis()
    data = await client.get(key)
    if data is None:
        return None
    return json.loads(data)


async def cache_delete(key: str) -> None:
    """Remove *key* from Redis cache."""
    client = await get_redis()
    await client.delete(key)
