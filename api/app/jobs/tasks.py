"""RQ task entry points. AI-02 supplies the profile extraction implementation."""

from __future__ import annotations

import json

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import DatabaseUnavailable, get_engine
from app.services.ai_cache import get_cached_json, set_cached_json


def process_profile_upload(upload_id: str) -> None:
    """Run the AI-02 extractor and persist its normalized fields.

    The extractor contract is ``app.ai.extract_profile.extract_profile(upload_id)``.
    It returns ``{"fields": [{"field", "value", "confidence", "excerpt"}, ...]}``.
    """
    try:
        with get_engine().begin() as connection:
            upload = connection.execute(
                text(
                    "SELECT id, user_id, status, file_hash FROM cv_uploads "
                    "WHERE id = CAST(:upload_id AS uuid) FOR UPDATE"
                ),
                {"upload_id": upload_id},
            ).mappings().first()
            if not upload:
                return
            connection.execute(
                text(
                    "UPDATE cv_uploads SET status = 'running', error = NULL "
                    "WHERE id = CAST(:upload_id AS uuid)"
                ),
                {"upload_id": upload_id},
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not start profile extraction") from exc

    cached = get_cached_json("profile_extraction", upload["file_hash"] or "")
    if cached is not None:
        _save_extraction(upload_id, str(upload["user_id"]), cached)
        return

    try:
        from app.ai.extract_profile import extract_profile

        extracted = extract_profile(upload_id)
        set_cached_json("profile_extraction", upload["file_hash"] or "", extracted)
    except ModuleNotFoundError as exc:
        if exc.name != "app.ai.extract_profile":
            _mark_upload_failed(upload_id, "PROFILE_EXTRACTION_FAILED")
            raise
        _mark_upload_failed(upload_id, "PROFILE_EXTRACTION_NOT_CONFIGURED")
        return
    except Exception:
        _mark_upload_failed(upload_id, "PROFILE_EXTRACTION_FAILED")
        raise

    try:
        _save_extraction(upload_id, str(upload["user_id"]), extracted)
    except Exception:
        _mark_upload_failed(upload_id, "PROFILE_EXTRACTION_FAILED")
        raise


def process_document_check(document_id: str) -> None:
    """Download a private document, call AI-04's extractor, then apply deterministic rules.

    AI-04 provides ``app.ai.check_document.check_document(document_id, content, doc_type)``.
    Its result is a JSON object with name, date_of_birth, number and expires_at fields.
    """
    from uuid import UUID

    from app.services.documents import (
        DocumentNotFound,
        fail_document,
        process_document_result,
    )
    from app.services.storage import download_private_file

    try:
        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    "SELECT d.id, d.file_path, d.doc_type, d.file_hash, u.ui_language FROM documents d "
                    "JOIN users u ON u.id = d.user_id WHERE d.id = CAST(:id AS uuid)"
                ),
                {"id": document_id},
            ).mappings().first()
        if not row:
            return
        document_uuid = UUID(document_id)
        cache_hash = row["file_hash"] or ""
        cached = get_cached_json("document_check", cache_hash)
        if cached is not None:
            process_document_result(document_uuid, cached)
            return
        content = download_private_file("documents", row["file_path"])
        try:
            from app.ai.check_document import check_document
        except ModuleNotFoundError as exc:
            if exc.name not in {"app.ai", "app.ai.check_document"}:
                raise
            fail_document(document_uuid, "CHECK_NOT_CONFIGURED", row["ui_language"])
            return
        result = check_document(document_id, content, row["doc_type"])
        if not isinstance(result, dict):
            raise ValueError("Document checker must return a JSON object")
        set_cached_json("document_check", cache_hash, result)
        process_document_result(document_uuid, result)
    except DocumentNotFound:
        return
    except Exception:
        try:
            fail_document(UUID(document_id), "DOCUMENT_CHECK_FAILED", row["ui_language"] if "row" in locals() and row else "fr")
        except Exception:
            pass
        raise


def _mark_upload_failed(upload_id: str, error: str) -> None:
    try:
        with get_engine().begin() as connection:
            connection.execute(
                text(
                    "UPDATE cv_uploads SET status = 'failed', error = :error "
                    "WHERE id = CAST(:upload_id AS uuid)"
                ),
                {"upload_id": upload_id, "error": error},
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not record the failed extraction") from exc


def _save_extraction(upload_id: str, user_id: str, extracted: dict) -> None:
    allowed = {
        "bac_year",
        "bac_stream",
        "bac_avg",
        "level",
        "major",
        "institution",
        "yearly_avgs",
        "lang_fr",
        "lang_en",
    }
    fields = extracted.get("fields")
    if not isinstance(fields, list):
        raise ValueError("Extractor result must contain a fields list")

    try:
        with get_engine().begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO student_profiles (user_id) VALUES (CAST(:user_id AS uuid)) "
                    "ON CONFLICT (user_id) DO NOTHING"
                ),
                {"user_id": user_id},
            )
            for item in fields:
                if not isinstance(item, dict) or item.get("field") not in allowed:
                    continue
                field = item["field"]
                value = item.get("value")
                confidence = item.get("confidence")
                excerpt = item.get("excerpt")
                if field == "yearly_avgs":
                    connection.execute(
                        text(
                            "UPDATE student_profiles SET yearly_avgs = CAST(:value AS jsonb), "
                            "updated_at = now() WHERE user_id = CAST(:user_id AS uuid)"
                        ),
                        {"user_id": user_id, "value": json.dumps(value or [])},
                    )
                else:
                    connection.execute(
                        text(
                            f"UPDATE student_profiles SET {field} = :value, updated_at = now() "
                            "WHERE user_id = CAST(:user_id AS uuid)"
                        ),
                        {"user_id": user_id, "value": value},
                    )
                field_status = "to_confirm" if value is not None else "missing"
                connection.execute(
                    text(
                        "INSERT INTO profile_field_meta "
                        "(user_id, field, source, confidence, excerpt, status) "
                        "VALUES (CAST(:user_id AS uuid), :field, 'cv', :confidence, :excerpt, :status) "
                        "ON CONFLICT (user_id, field) DO UPDATE SET source = 'cv', "
                        "confidence = EXCLUDED.confidence, excerpt = EXCLUDED.excerpt, "
                        "status = EXCLUDED.status"
                    ),
                    {
                        "user_id": user_id,
                        "field": field,
                        "confidence": confidence,
                        "excerpt": excerpt,
                        "status": field_status,
                    },
                )
            connection.execute(
                text(
                    "UPDATE cv_uploads SET status = 'done', extracted = CAST(:extracted AS jsonb), "
                    "error = NULL WHERE id = CAST(:upload_id AS uuid)"
                ),
                {"upload_id": upload_id, "extracted": json.dumps(extracted, ensure_ascii=False)},
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not save profile extraction") from exc
