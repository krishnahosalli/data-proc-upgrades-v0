"""Redis configuration and client"""

import redis.asyncio as redis
from app.core.config import settings

# Create Redis client
redis_client = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    retry_on_timeout=True,
    health_check_interval=30,
)

class RedisService:
    """Redis service for caching and session management"""
    
    def __init__(self, client: redis.Redis):
        self.client = client
    
    async def get(self, key: str) -> str | None:
        """Get value by key"""
        return await self.client.get(key)
    
    async def set(self, key: str, value: str, expire: int = None) -> bool:
        """Set key-value pair with optional expiration"""
        return await self.client.set(key, value, ex=expire)
    
    async def delete(self, key: str) -> int:
        """Delete key"""
        return await self.client.delete(key)
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        return bool(await self.client.exists(key))
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for key"""
        return await self.client.expire(key, seconds)

# Create Redis service instance
redis_service = RedisService(redis_client)
