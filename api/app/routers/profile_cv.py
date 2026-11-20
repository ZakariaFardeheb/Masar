"""CV/transcript uploads and extraction-job polling."""

from __future__ import annotations

import hashlib
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from rq import Retry

from app.auth import CurrentUser, get_current_user
from app.db import DatabaseUnavailable
from app.jobs.queue import get_queue
from app.jobs.tasks import process_profile_upload
from app.services.cv_uploads import (
    create_cv_upload,
    get_cv_upload,
    has_ai_consent,
    mark_enqueue_failed,
)
from app.services.profile import get_profile
from app.services.storage import StorageUnavailable, remove_private_files, upload_private_file


router = APIRouter(prefix="/profile/cv", tags=["profile"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_FILES = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        b"PK\x03\x04",
    ),
}


class UploadAccepted(BaseModel):
    upload_id: UUID
    status: Literal["queued"]


class ExtractedField(BaseModel):
    field: str
    value: Any = None
    status: Literal["extracted", "to_confirm", "missing", "confirmed"]
    confidence: float | None = None
    excerpt: str | None = None


class UploadStatus(BaseModel):
    upload_id: UUID
    status: Literal["queued", "running", "done", "failed", "thin"]
    fields: list[ExtractedField]
    missing: list[str]
    error: str | None = None


def _raise_db_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={"code": "DATABASE_UNAVAILABLE", "message": "Upload data is temporarily unavailable."},
    )


@router.post("", response_model=UploadAccepted, status_code=status.HTTP_202_ACCEPTED)
async def upload_profile_document(
    file: UploadFile = File(...),
    doc_kind: Literal["cv", "bac_transcript", "univ_transcript"] = Form(...),
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        consented = has_ai_consent(user.id)
    except DatabaseUnavailable as exc:
        raise _raise_db_unavailable() from exc
    if not consented:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "AI processing consent is required for this upload."},
        )

    filename = (file.filename or "").lower()
    extension = next((ext for ext in ALLOWED_FILES if filename.endswith(ext)), None)
    expected = ALLOWED_FILES.get(extension or "")
    if not expected or file.content_type != expected[0]:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail={"code": "UNSUPPORTED_FILE", "message": "Use a PDF, DOCX, JPG, or PNG file."},
        )

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"code": "FILE_TOO_LARGE", "message": "The maximum upload size is 10 MB."},
        )
    if not content or not content.startswith(expected[1]):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail={"code": "UNSUPPORTED_FILE", "message": "The file content does not match its type."},
        )

    upload_id = uuid4()
    file_hash = hashlib.sha256(content).hexdigest()
    file_path = f"{user.id}/{upload_id}{extension}"
    try:
        upload_private_file("cv", file_path, content, expected[0])
    except StorageUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "STORAGE_UNAVAILABLE", "message": "The file could not be stored securely."},
        ) from exc

    try:
        create_cv_upload(upload_id, user.id, doc_kind, file_path, file_hash)
    except LookupError as exc:
        try:
            remove_private_files("cv", [file_path])
        except StorageUnavailable:
            pass
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Complete account setup before uploading a file."},
        ) from exc
    except DatabaseUnavailable as exc:
        try:
            remove_private_files("cv", [file_path])
        except StorageUnavailable:
            pass
        raise _raise_db_unavailable() from exc

    try:
        get_queue().enqueue(
            process_profile_upload,
            str(upload_id),
            job_id=str(upload_id),
            job_timeout=300,
            result_ttl=600,
            failure_ttl=86400,
            retry=Retry(max=2, interval=[30, 60]),
        )
    except Exception as exc:
        try:
            mark_enqueue_failed(upload_id)
        except DatabaseUnavailable:
            pass
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "QUEUE_UNAVAILABLE", "message": "The extraction job could not be queued."},
        ) from exc

    return {"upload_id": upload_id, "status": "queued"}


@router.get("/{upload_id}", response_model=UploadStatus)
def read_upload_status(
    upload_id: UUID,
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        upload = get_cv_upload(upload_id, user.id)
        if not upload:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Upload not found."},
            )
        bundle = get_profile(user.id)
    except DatabaseUnavailable as exc:
        raise _raise_db_unavailable() from exc

    extraction = upload.get("extracted") or {}
    raw_fields = extraction.get("fields", []) if isinstance(extraction, dict) else []
    fields = []
    for item in raw_fields:
        if not isinstance(item, dict) or not isinstance(item.get("field"), str):
            continue
        value = item.get("value")
        fields.append(
            {
                "field": item["field"],
                "value": value,
                "status": item.get("status", "to_confirm" if value is not None else "missing"),
                "confidence": item.get("confidence", 0 if value is None else None),
                "excerpt": item.get("excerpt"),
            }
        )

    return {
        "upload_id": upload_id,
        "status": upload["status"],
        "fields": fields,
        "missing": bundle["missing"],
        "error": upload["error"],
    }
