"""Optional Redis cache adapter with in-memory fallback."""

from typing import Any

import redis.asyncio as redis

from backend.core.config import get_settings


class Cache:
    """Small async cache abstraction used for future search/report reuse."""

    def __init__(self) -> None:
        settings = get_settings()
        self._memory: dict[str, Any] = {}
        self._redis = redis.from_url(settings.redis_url) if settings.redis_url else None

    async def get(self, key: str) -> Any:
        if self._redis:
            value = await self._redis.get(key)
            return value.decode("utf-8") if value else None
        return self._memory.get(key)

    async def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        if self._redis:
            await self._redis.set(key, value, ex=ttl)
            return
        self._memory[key] = value

