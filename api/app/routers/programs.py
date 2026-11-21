"""Programme cost detail and comparison endpoints."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.auth import CurrentUser, get_current_user
from app.db import DatabaseUnavailable
from app.services.costs import (
    CostPlanRequired,
    CostProgramNotFound,
    ExchangeRateUnavailable,
    get_program_cost,
    record_free_cost_view,
)

router = APIRouter(tags=["programmes"])


@router.get("/programs/{program_id}")
def programme_detail(
    program_id: UUID,
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    from app.db import get_engine

    try:
        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    "SELECT p.id, p.title, p.level, p.language, p.min_avg, p.required_lang_level, "
                    "p.field_family, p.tuition_eur, p.application_fee_eur, p.deadline, p.verified_at, "
                    "i.name AS institution, i.city, i.country_code FROM programs p "
                    "JOIN institutions i ON i.id=p.institution_id "
                    "WHERE p.id=CAST(:id AS uuid) AND p.status='published'"
                ),
                {"id": str(program_id)},
            ).mappings().first()
    except SQLAlchemyError as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Programme data is temporarily unavailable."}) from exc
    if not row:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Programme not found."})
    return dict(row)


@router.get("/programs/{program_id}/cost")
def programme_cost(
    program_id: UUID,
    scenario: Literal["budget", "standard", "comfortable"] = "standard",
    language: Literal["fr", "ar"] = Query("fr"),
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    if user.plan == "free" and scenario != "standard":
        raise HTTPException(403, detail={"code": "PLAN_REQUIRED", "message": "Scenario comparisons require a paid plan."})
    try:
        result = get_program_cost(program_id, user.id, scenario, language)
        record_free_cost_view(user.id, program_id, user.plan)
        return result
    except CostProgramNotFound as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Programme not found."}) from exc
    except CostPlanRequired as exc:
        raise HTTPException(403, detail={"code": "PLAN_REQUIRED", "message": "The free plan includes one programme cost breakdown."}) from exc
    except ExchangeRateUnavailable as exc:
        raise HTTPException(503, detail={"code": "FX_UNAVAILABLE", "message": "Cost conversion is temporarily unavailable."}) from exc
    except DatabaseUnavailable as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Cost details are temporarily unavailable."}) from exc


@router.get("/compare")
def compare_program_costs(
    program_ids: list[UUID] = Query(...),
    scenario: Literal["budget", "standard", "comfortable"] = "standard",
    language: Literal["fr", "ar"] = Query("fr"),
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    if user.plan == "free":
        raise HTTPException(403, detail={"code": "PLAN_REQUIRED", "message": "Programme comparison requires a paid plan."})
    unique_ids = list(dict.fromkeys(program_ids))
    if not 2 <= len(unique_ids) <= 3:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Choose two or three programmes to compare."})
    results = []
    for program_id in unique_ids:
        try:
            results.append(get_program_cost(program_id, user.id, scenario, language))
        except CostProgramNotFound as exc:
            raise HTTPException(404, detail={"code": "NOT_FOUND", "message": f"Programme {program_id} not found."}) from exc
        except ExchangeRateUnavailable as exc:
            raise HTTPException(503, detail={"code": "FX_UNAVAILABLE", "message": "Cost conversion is temporarily unavailable."}) from exc
        except DatabaseUnavailable as exc:
            raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Cost details are temporarily unavailable."}) from exc
    return {"scenario": scenario, "items": results}
