"""Runtime configuration loaded from the environment or ``api/.env``."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)


@lru_cache
def get_setting(name: str, default: str | None = None) -> str | None:
    """Read a setting once so services share a consistent process configuration."""
    return os.getenv(name, default)


def required_setting(name: str) -> str:
    value = get_setting(name)
    if not value:
        raise RuntimeError(f"Required configuration is missing: {name}")
    return value
