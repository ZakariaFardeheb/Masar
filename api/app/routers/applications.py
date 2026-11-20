"""Application tracking and student dashboard endpoints."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict

from app.auth import CurrentUser, get_current_user, require_plans
from app.db import DatabaseUnavailable
from app.services.applications import (
    ApplicationNotFound,
    InvalidApplicationUpdate,
    follow_programme,
    get_dashboard,
    list_applications,
    update_application,
)


router = APIRouter(tags=["applications"])
PAID_USER = Depends(require_plans("standard", "premium"))


class FollowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    program_id: UUID


class ApplicationPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["in_preparation", "submitted", "under_review", "accepted", "rejected", "enrolled"] | None = None
    muted: bool | None = None


def _db_error() -> HTTPException:
    return HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Application data is temporarily unavailable."})


@router.get("/applications")
def applications_list(user: CurrentUser = PAID_USER) -> dict[str, Any]:
    try:
        return {"items": list_applications(user.id)}
    except DatabaseUnavailable as exc:
        raise _db_error() from exc


@router.post("/applications", status_code=201)
def follow_application(payload: FollowRequest, user: CurrentUser = PAID_USER) -> dict[str, Any]:
    try:
        return follow_programme(user.id, payload.program_id)
    except ApplicationNotFound as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Published programme not found."}) from exc
    except DatabaseUnavailable as exc:
        raise _db_error() from exc


@router.patch("/applications/{application_id}")
def patch_application(
    application_id: UUID,
    payload: ApplicationPatch,
    user: CurrentUser = PAID_USER,
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    try:
        return update_application(user.id, application_id, updates)
    except ApplicationNotFound as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Application not found."}) from exc
    except InvalidApplicationUpdate as exc:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Provide a status or mute value."}) from exc
    except DatabaseUnavailable as exc:
        raise _db_error() from exc


@router.get("/dashboard")
def dashboard(
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    language = (accept_language or "fr").split(",", maxsplit=1)[0].split("-", maxsplit=1)[0].lower()
    try:
        return get_dashboard(user.id, "ar" if language == "ar" else "fr")
    except DatabaseUnavailable as exc:
        raise _db_error() from exc
