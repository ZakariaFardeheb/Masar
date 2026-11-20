"""Persistence helpers for private CV and transcript extraction jobs."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import DatabaseUnavailable, get_engine


def has_ai_consent(user_id: str) -> bool:
    try:
        with get_engine().connect() as connection:
            return bool(
                connection.execute(
                    text(
                        "SELECT 1 FROM consents WHERE user_id = CAST(:user_id AS uuid) "
                        "AND scope = 'cv_ai' AND revoked_at IS NULL LIMIT 1"
                    ),
                    {"user_id": user_id},
                ).first()
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not check AI consent") from exc


def create_cv_upload(
    upload_id: UUID,
    user_id: str,
    doc_kind: str,
    file_path: str,
    file_hash: str,
) -> None:
    try:
        with get_engine().begin() as connection:
            user_exists = connection.execute(
                text("SELECT 1 FROM users WHERE id = CAST(:user_id AS uuid)"),
                {"user_id": user_id},
            ).first()
            if not user_exists:
                raise LookupError("The account is not initialized")
            connection.execute(
                text(
                    "INSERT INTO cv_uploads (id, user_id, doc_kind, file_path, file_hash, status) "
                    "VALUES (CAST(:upload_id AS uuid), CAST(:user_id AS uuid), :doc_kind, "
                    ":file_path, :file_hash, 'queued')"
                ),
                {
                    "upload_id": str(upload_id),
                    "user_id": user_id,
                    "doc_kind": doc_kind,
                    "file_path": file_path,
                    "file_hash": file_hash,
                },
            )
    except LookupError:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not save the upload record") from exc


def mark_enqueue_failed(upload_id: UUID) -> None:
    try:
        with get_engine().begin() as connection:
            connection.execute(
                text(
                    "UPDATE cv_uploads SET status = 'failed', error = 'QUEUE_UNAVAILABLE' "
                    "WHERE id = CAST(:upload_id AS uuid)"
                ),
                {"upload_id": str(upload_id)},
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not record the queue failure") from exc


def get_cv_upload(upload_id: UUID, user_id: str) -> dict[str, Any] | None:
    try:
        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    "SELECT id, status::text AS status, extracted, error, created_at "
                    "FROM cv_uploads WHERE id = CAST(:upload_id AS uuid) "
                    "AND user_id = CAST(:user_id AS uuid)"
                ),
                {"upload_id": str(upload_id), "user_id": user_id},
            ).mappings().first()
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read the upload status") from exc
    return dict(row) if row else None
