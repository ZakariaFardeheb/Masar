"""Motivation-letter review and version history."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.ai.files import file_to_text
from app.ai.review_letter import review_letter
from app.auth import CurrentUser, require_plans
from app.db import DatabaseUnavailable, get_engine


router = APIRouter(tags=["letters"])
PAID_USER = Depends(require_plans("standard", "premium"))
MAX_LETTER_BYTES = 10 * 1024 * 1024
ALLOWED_LETTER_TYPES = {".pdf", ".docx", ".txt"}


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code, detail={"code": code, "message": message})


def _latest_letter(user_id: str, program_id: UUID) -> dict[str, Any] | None:
    with get_engine().connect() as connection:
        return connection.execute(
            text(
                "SELECT l.id, l.version, l.text, l.scores, l.feedback, l.created_at, "
                "l.program_id, p.title AS program, i.name AS institution "
                "FROM letters l JOIN programs p ON p.id = l.program_id "
                "JOIN institutions i ON i.id = p.institution_id "
                "WHERE l.user_id = CAST(:user_id AS uuid) AND l.program_id = CAST(:program_id AS uuid) "
                "ORDER BY l.version DESC LIMIT 1"
            ),
            {"user_id": user_id, "program_id": str(program_id)},
        ).mappings().first()


def _latest_user_letter(user_id: str) -> dict[str, Any] | None:
    with get_engine().connect() as connection:
        return connection.execute(
            text(
                "SELECT l.id, l.version, l.text, l.scores, l.feedback, l.created_at, l.program_id, "
                "p.title AS program, i.name AS institution FROM letters l "
                "JOIN programs p ON p.id = l.program_id JOIN institutions i ON i.id = p.institution_id "
                "WHERE l.user_id = CAST(:user_id AS uuid) ORDER BY l.created_at DESC LIMIT 1"
            ),
            {"user_id": user_id},
        ).mappings().first()


def _response(row: Any) -> dict[str, Any]:
    paragraphs = [part.strip() for part in row["text"].split("\n\n") if part.strip()]
    return {
        "letter_id": str(row["id"]),
        "version": row["version"],
        "file_name": row.get("file_name") or "Motivation letter",
        "program": row["program"],
        "institution": row["institution"],
        "paragraphs": paragraphs,
        "scores": row["scores"],
        "delta_since_previous": row.get("delta_since_previous", 0),
        "feedback": row["feedback"],
        "remaining_reviews": max(0, 3 - row["version"]),
        "max_reviews": 3,
    }


@router.post("/letters/review")
async def review_uploaded_letter(
    program_id: UUID = Form(...),
    file: UploadFile | None = File(default=None),
    letter_text: str | None = Form(default=None, alias="text"),
    user: CurrentUser = PAID_USER,
) -> dict[str, Any]:
    if (file is None) == (letter_text is None):
        raise _error(400, "VALIDATION", "Provide exactly one letter file or text value.")
    filename = "Motivation letter.txt"
    if file is not None:
        filename = file.filename or "Motivation letter"
        extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if extension not in ALLOWED_LETTER_TYPES:
            raise _error(415, "UNSUPPORTED_FILE", "Use a PDF, DOCX, or TXT letter.")
        content = await file.read(MAX_LETTER_BYTES + 1)
        if len(content) > MAX_LETTER_BYTES:
            raise _error(413, "FILE_TOO_LARGE", "The maximum file size is 10 MB.")
        if extension == ".pdf" and not content.startswith(b"%PDF-"):
            raise _error(415, "UNSUPPORTED_FILE", "The file content does not match its type.")
        try:
            letter_text = file_to_text(content, filename)
        except Exception as exc:
            raise _error(400, "VALIDATION", "The letter file could not be read.") from exc
    if not letter_text or not letter_text.strip():
        raise _error(400, "VALIDATION", "The motivation letter is empty.")
    if len(letter_text) > 50_000:
        raise _error(400, "VALIDATION", "The motivation letter is too long.")

    try:
        with get_engine().connect() as connection:
            context = connection.execute(
                text(
                    "SELECT p.level, p.major, u.full_name, p.target_level, "
                    "pr.title, pr.level AS program_level, pr.field_family, i.name AS institution "
                    "FROM student_profiles p JOIN users u ON u.id = p.user_id "
                    "JOIN programs pr ON pr.id = CAST(:program_id AS uuid) "
                    "JOIN institutions i ON i.id = pr.institution_id "
                    "WHERE p.user_id = CAST(:user_id AS uuid) AND pr.status = 'published'"
                ),
                {"user_id": user.id, "program_id": str(program_id)},
            ).mappings().first()
            if not context:
                raise _error(404, "NOT_FOUND", "Confirmed profile or published programme not found.")
            previous = connection.execute(
                text("SELECT id, version, scores FROM letters WHERE user_id = CAST(:id AS uuid) "
                     "AND program_id = CAST(:program_id AS uuid) ORDER BY version DESC LIMIT 1"),
                {"id": user.id, "program_id": str(program_id)},
            ).mappings().first()
            if previous and previous["version"] >= 3:
                raise _error(429, "FAIR_USE_LIMIT", "You have reached the three-review limit for this programme.")
        result = review_letter(
            letter_text,
            {"full_name": context["full_name"], "level": context["level"], "major": context["major"]},
            {"title": context["title"], "level": context["program_level"],
             "field_family": context["field_family"], "institution": context["institution"]},
            user_id=user.id,
        )
        scores = result["scores"]
        prior_total = previous["scores"].get("total", 0) if previous else 0
        with get_engine().begin() as connection:
            row = connection.execute(
                text(
                    "INSERT INTO letters (user_id, program_id, version, text, scores, feedback) "
                    "VALUES (CAST(:user_id AS uuid), CAST(:program_id AS uuid), :version, :letter, "
                    "CAST(:scores AS jsonb), CAST(:feedback AS jsonb)) RETURNING id, version"
                ),
                {"user_id": user.id, "program_id": str(program_id),
                 "version": previous["version"] + 1 if previous else 1, "letter": letter_text,
                 "scores": json.dumps(scores), "feedback": json.dumps(result["feedback"], ensure_ascii=False)},
            ).mappings().one()
        full = _latest_letter(user.id, program_id)
        response = _response({**dict(full), "file_name": filename,
                              "delta_since_previous": scores["total"] - prior_total})
        response["letter_id"] = str(row["id"])
        return response
    except HTTPException:
        raise
    except DatabaseUnavailable as exc:
        raise _error(503, "DATABASE_UNAVAILABLE", "Letter review is temporarily unavailable.") from exc
    except SQLAlchemyError as exc:
        raise _error(503, "DATABASE_UNAVAILABLE", "Letter review is temporarily unavailable.") from exc
    except Exception as exc:
        raise _error(503, "AI_UNAVAILABLE", "Letter review is temporarily unavailable.") from exc


@router.get("/letters")
def list_letter_versions(
    program_id: UUID | None = None,
    user: CurrentUser = PAID_USER,
) -> dict[str, Any]:
    try:
        row = _latest_letter(user.id, program_id) if program_id else _latest_user_letter(user.id)
    except SQLAlchemyError as exc:
        raise _error(503, "DATABASE_UNAVAILABLE", "Letter history is temporarily unavailable.") from exc
    if not row:
        raise _error(404, "NOT_FOUND", "No letter review exists for this programme.")
    return _response(row)
