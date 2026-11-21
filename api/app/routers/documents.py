"""Paid-plan application checklist and secure document upload/status APIs."""

from __future__ import annotations

import hashlib
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel
from rq import Retry

from app.auth import CurrentUser, require_plans
from app.db import DatabaseUnavailable
from app.jobs.queue import get_queue
from app.jobs.tasks import process_document_check
from app.services.cv_uploads import has_ai_consent
from app.services.documents import (
    DocumentFairUseLimit,
    DocumentNotFound,
    DocumentProgramInvalid,
    FairUseConfigurationUnavailable,
    create_document,
    fail_document,
    get_checklist,
    get_document,
    record_document_read,
)
from app.services.storage import (
    StorageUnavailable,
    create_private_signed_url,
    remove_private_files,
    upload_private_file,
)


router = APIRouter(tags=["documents"])
PAID_USER = Depends(require_plans("standard", "premium"))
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


class ChecklistItem(BaseModel):
    doc_type: str
    label: str
    detail: str
    required: bool
    translation_needed: bool
    notes: str | None = None
    status: Literal["missing", "uploaded", "checking", "accepted", "issue"]
    document_id: UUID | None = None
    issues: list[dict[str, Any]]


class ChecklistResponse(BaseModel):
    program_id: UUID
    program: str
    procedure: str
    deadline: Any = None
    days_left: int | None = None
    readiness: int
    accepted: int
    total: int
    items: list[ChecklistItem]
    vault: list[dict[str, Any]]


class DocumentAccepted(BaseModel):
    document_id: UUID
    status: Literal["checking"]


class DocumentStatus(BaseModel):
    document_id: UUID
    doc_type: str
    status: Literal["uploaded", "checking", "accepted", "issue"]
    issues: list[dict[str, Any]]
    expires_at: Any = None
    created_at: Any


def _db_error() -> HTTPException:
    return HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Document data is temporarily unavailable."})


@router.get("/checklist", response_model=ChecklistResponse)
def read_checklist(
    program_id: UUID,
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
    user: CurrentUser = PAID_USER,
) -> dict[str, Any]:
    try:
        language = (accept_language or "fr").split(",", maxsplit=1)[0].split("-", maxsplit=1)[0].lower()
        return get_checklist(user.id, program_id, "ar" if language == "ar" else "fr")
    except DocumentNotFound as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Programme not found."}) from exc
    except DatabaseUnavailable as exc:
        raise _db_error() from exc


@router.post("/documents", response_model=DocumentAccepted, status_code=202)
async def upload_document(
    file: UploadFile = File(...),
    doc_type: Literal["passport", "transcript", "bac_certificate"] = Form(...),
    program_id: UUID | None = Form(default=None),
    user: CurrentUser = PAID_USER,
) -> dict[str, Any]:
    try:
        if not has_ai_consent(user.id):
            raise HTTPException(403, detail={"code": "FORBIDDEN", "message": "AI processing consent is required."})
    except DatabaseUnavailable as exc:
        raise _db_error() from exc

    filename = (file.filename or "").lower()
    extension = next((ext for ext in ALLOWED_FILES if filename.endswith(ext)), None)
    expected = ALLOWED_FILES.get(extension or "")
    if not expected or file.content_type != expected[0]:
        raise HTTPException(415, detail={"code": "UNSUPPORTED_FILE", "message": "Use a PDF, DOCX, JPG, or PNG file."})
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, detail={"code": "FILE_TOO_LARGE", "message": "The maximum upload size is 10 MB."})
    if not content or not content.startswith(expected[1]):
        raise HTTPException(415, detail={"code": "UNSUPPORTED_FILE", "message": "The file content does not match its type."})

    document_id = uuid4()
    file_path = f"{user.id}/{document_id}{extension}"
    try:
        upload_private_file("documents", file_path, content, expected[0])
    except StorageUnavailable as exc:
        raise HTTPException(503, detail={"code": "STORAGE_UNAVAILABLE", "message": "The document could not be stored securely."}) from exc

    try:
        create_document(document_id, user.id, doc_type, file_path, hashlib.sha256(content).hexdigest(), program_id)
    except DocumentFairUseLimit as exc:
        try:
            remove_private_files("documents", [file_path])
        except StorageUnavailable:
            pass
        raise HTTPException(429, detail={"code": "FAIR_USE_LIMIT", "message": "You reached today's document-check limit."}) from exc
    except FairUseConfigurationUnavailable as exc:
        try:
            remove_private_files("documents", [file_path])
        except StorageUnavailable:
            pass
        raise HTTPException(503, detail={"code": "FAIR_USE_UNAVAILABLE", "message": "Document checks are not configured yet."}) from exc
    except DocumentProgramInvalid as exc:
        try:
            remove_private_files("documents", [file_path])
        except StorageUnavailable:
            pass
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Follow a published programme before uploading its documents."}) from exc
    except DocumentNotFound as exc:
        try:
            remove_private_files("documents", [file_path])
        except StorageUnavailable:
            pass
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Account not found."}) from exc
    except DatabaseUnavailable as exc:
        try:
            remove_private_files("documents", [file_path])
        except StorageUnavailable:
            pass
        raise _db_error() from exc

    try:
        get_queue().enqueue(
            process_document_check,
            str(document_id),
            job_id=str(document_id),
            job_timeout=300,
            result_ttl=600,
            failure_ttl=86400,
            retry=Retry(max=2, interval=[30, 60]),
        )
    except Exception as exc:
        try:
            fail_document(document_id, "QUEUE_UNAVAILABLE")
        except DatabaseUnavailable:
            pass
        raise HTTPException(503, detail={"code": "QUEUE_UNAVAILABLE", "message": "The document check could not be queued."}) from exc
    return {"document_id": document_id, "status": "checking"}


@router.get("/documents/{document_id}", response_model=DocumentStatus)
def read_document(
    document_id: UUID,
    user: CurrentUser = PAID_USER,
) -> dict[str, Any]:
    try:
        document = get_document(user.id, document_id)
        if not document:
            raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Document not found."})
        record_document_read(user.id, document_id)
    except DatabaseUnavailable as exc:
        raise _db_error() from exc
    return {
        "document_id": document["id"],
        "doc_type": document["doc_type"],
        "status": document["status"],
        "issues": document["issues"] or [],
        "expires_at": document["expires_at"],
        "created_at": document["created_at"],
    }


@router.get("/documents/{document_id}/download-url")
def signed_document_url(
    document_id: UUID,
    user: CurrentUser = PAID_USER,
) -> dict[str, Any]:
    try:
        document = get_document(user.id, document_id)
        if not document:
            raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Document not found."})
        record_document_read(user.id, document_id)
        url = create_private_signed_url("documents", document["file_path"], 600)
    except DatabaseUnavailable as exc:
        raise _db_error() from exc
    except StorageUnavailable as exc:
        raise HTTPException(503, detail={"code": "STORAGE_UNAVAILABLE", "message": "The document is temporarily unavailable."}) from exc
    return {"document_id": document_id, "signed_url": url, "expires_in": 600}
