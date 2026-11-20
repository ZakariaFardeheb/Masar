"""Redis and RQ connection factories."""

from __future__ import annotations

from functools import lru_cache

from redis import Redis
from rq import Queue

from app.config import get_setting


@lru_cache(maxsize=1)
def get_redis() -> Redis:
    redis_url = get_setting("REDIS_URL", "redis://localhost:6379")
    if not redis_url:
        raise RuntimeError("REDIS_URL is not configured")
    return Redis.from_url(redis_url, socket_connect_timeout=5, health_check_interval=30)


def get_queue() -> Queue:
    return Queue("default", connection=get_redis(), default_timeout=300)
