"""Best-effort 24-hour Redis cache for deterministic AI task outputs."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from redis.exceptions import RedisError

from app.jobs.queue import get_redis


def cache_key(task: str, input_hash: str, model: str = "default", prompt_version: str = "v1") -> str:
    material = f"{task}:{model}:{prompt_version}:{input_hash}".encode("utf-8")
    return "ai-result:" + hashlib.sha256(material).hexdigest()


def get_cached_json(task: str, input_hash: str, model: str = "default", prompt_version: str = "v1") -> Any | None:
    try:
        value = get_redis().get(cache_key(task, input_hash, model, prompt_version))
        return json.loads(value) if value else None
    except (RedisError, RuntimeError, ValueError, TypeError):
        return None


def set_cached_json(
    task: str,
    input_hash: str,
    value: Any,
    *,
    model: str = "default",
    prompt_version: str = "v1",
    ttl_seconds: int = 86_400,
) -> None:
    try:
        encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        get_redis().setex(cache_key(task, input_hash, model, prompt_version), ttl_seconds, encoded)
    except (RedisError, RuntimeError, TypeError, ValueError):
        return
