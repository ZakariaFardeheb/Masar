"""Small synchronous database access layer for request-time identity lookups."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_setting


class DatabaseUnavailable(RuntimeError):
    """Raised when database-backed authorization cannot be resolved."""


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    database_url = get_setting("DATABASE_URL")
    if not database_url:
        raise DatabaseUnavailable("DATABASE_URL is not configured")

    # SQLAlchemy otherwise selects psycopg2 for postgresql:// URLs.
    if database_url.startswith("postgres://"):
        database_url = "postgresql+psycopg://" + database_url.removeprefix("postgres://")
    elif database_url.startswith("postgresql://"):
        database_url = "postgresql+psycopg://" + database_url.removeprefix("postgresql://")

    try:
        return create_engine(database_url, pool_pre_ping=True, pool_size=5, max_overflow=5)
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not initialize the database connection") from exc


def get_user_access(user_id: str) -> dict[str, Any] | None:
    """Return role and plan from the application users table, if provisioned."""
    try:
        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    "SELECT role::text AS role, plan::text AS plan "
                    "FROM users WHERE id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id},
            ).mappings().first()
    except DatabaseUnavailable:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read the user's application role") from exc

    return dict(row) if row else None
