import json
from typing import Any

from redis.exceptions import RedisError
from redis.asyncio import Redis

from app.core.config import get_settings


class CacheManager:
    def __init__(self) -> None:
        self.client: Redis | None = None

    async def connect(self) -> None:
        settings = get_settings()
        if settings.enable_redis_cache:
            try:
                self.client = Redis.from_url(settings.redis_url, decode_responses=True)
                await self.client.ping()
            except RedisError:
                self.client = None

    async def disconnect(self) -> None:
        if self.client is not None:
            await self.client.aclose()

    async def get_json(self, key: str) -> dict[str, Any] | None:
        if self.client is None:
            return None
        try:
            data = await self.client.get(key)
        except RedisError:
            return None
        if not data:
            return None
        return json.loads(data)

    async def set_json(self, key: str, value: dict[str, Any], ttl_seconds: int = 3600) -> None:
        if self.client is None:
            return
        try:
            await self.client.set(key, json.dumps(value), ex=ttl_seconds)
        except RedisError:
            return


cache_manager = CacheManager()
