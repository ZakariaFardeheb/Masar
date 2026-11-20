"""Premium agency recommendations and comparison."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth import CurrentUser, get_current_user
from app.db import DatabaseUnavailable
from app.services.agencies import (
    AgencyNotFound,
    compare_agencies,
    get_agency_detail,
    list_agencies,
    locked_agency_count,
)


router = APIRouter(prefix="/agencies", tags=["agencies"])
AgencyService = Literal["orientation", "full_file", "visa_file", "housing"]


@router.get("")
def agencies_list(
    country: str | None = None,
    service: AgencyService | None = None,
    sort: Literal["rank"] = "rank",
    show_low: bool = False,
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        if user.plan != "premium":
            count = locked_agency_count(user.id, country)
            raise HTTPException(
                403,
                detail={
                    "code": "PLAN_REQUIRED",
                    "message": "Disponible avec le plan Premium.",
                    "details": {"required_plan": "premium", "agencies_count": count},
                },
            )
        return list_agencies(user.id, country, service, show_low)
    except DatabaseUnavailable as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Agency rankings are temporarily unavailable."}) from exc


@router.get("/compare")
def agencies_compare(
    agency_ids: list[UUID] = Query(...),
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    if user.plan != "premium":
        raise HTTPException(403, detail={"code": "PLAN_REQUIRED", "message": "Agency comparison requires Premium.", "details": {"required_plan": "premium"}})
    unique_ids = list(dict.fromkeys(agency_ids))
    if not 2 <= len(unique_ids) <= 3:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Choose two or three agencies to compare."})
    try:
        return {"items": compare_agencies(user.id, unique_ids)}
    except AgencyNotFound as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "One or more agencies were not found."}) from exc
    except DatabaseUnavailable as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Agency comparison is temporarily unavailable."}) from exc


@router.get("/{agency_id}")
def agency_detail(
    agency_id: UUID,
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    if user.plan != "premium":
        raise HTTPException(403, detail={"code": "PLAN_REQUIRED", "message": "Agency details require Premium.", "details": {"required_plan": "premium"}})
    try:
        return get_agency_detail(user.id, agency_id)
    except AgencyNotFound as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Agency not found."}) from exc
    except DatabaseUnavailable as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Agency details are temporarily unavailable."}) from exc
