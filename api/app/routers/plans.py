"""Plan features and upgrade requests, including the demo-only switch."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.auth import CurrentUser, get_current_user
from app.config import get_setting
from app.db import DatabaseUnavailable, get_engine


router = APIRouter(prefix="/plans", tags=["plans"])
PlanChoice = Literal["standard", "premium"]
PLAN_LEVEL = {"free": 0, "standard": 1, "premium": 2}
PLAN_FEATURES = {
    "free": ["profile", "top_3_matches", "one_programme_cost", "dashboard"],
    "standard": ["profile", "all_matches", "filters", "programme_comparison", "all_cost_scenarios", "application_file", "deadline_emails"],
    "premium": ["profile", "all_matches", "filters", "programme_comparison", "all_cost_scenarios", "application_file", "deadline_emails", "agency_recommendations", "agency_comparison"],
}


class UpgradeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan: PlanChoice


@router.get("")
def plans(user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    return {
        "current_plan": user.plan,
        "plans": [{"id": plan, "features": features} for plan, features in PLAN_FEATURES.items()],
    }


@router.post("/upgrade-request")
def request_upgrade(payload: UpgradeRequest, user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    if PLAN_LEVEL[payload.plan] <= PLAN_LEVEL[user.plan]:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Choose a plan above your current plan."})
    demo_mode = (get_setting("DEMO_MODE", "false") or "false").lower() == "true"
    try:
        with get_engine().begin() as connection:
            request = connection.execute(
                text("INSERT INTO upgrade_requests (user_id, plan, status) VALUES (CAST(:id AS uuid), :plan, :status) "
                     "RETURNING id, plan::text AS plan, status, created_at"),
                {"id": user.id, "plan": payload.plan, "status": "done" if demo_mode else "open"},
            ).mappings().one()
            if demo_mode:
                old_plan = connection.execute(
                    text("SELECT plan::text FROM users WHERE id = CAST(:id AS uuid) FOR UPDATE"), {"id": user.id}
                ).scalar_one_or_none() or user.plan
                connection.execute(
                    text("UPDATE users SET plan = CAST(:plan AS plan_type) WHERE id = CAST(:id AS uuid)"),
                    {"id": user.id, "plan": payload.plan},
                )
                connection.execute(
                    text("INSERT INTO plan_changes (user_id, from_plan, to_plan, reason) "
                         "VALUES (CAST(:id AS uuid), CAST(:old AS plan_type), CAST(:new AS plan_type), 'demo_switch')"),
                    {"id": user.id, "old": old_plan, "new": payload.plan},
                )
                connection.execute(
                    text("INSERT INTO audit_logs (actor_id, action, target, meta) "
                         "VALUES (CAST(:id AS uuid), 'plan_change', :target, CAST(:meta AS jsonb))"),
                    {"id": user.id, "target": user.id, "meta": '{"reason":"demo_switch"}'},
                )
            return {"request_id": str(request["id"]), "plan": request["plan"], "status": request["status"], "current_plan": payload.plan if demo_mode else user.plan}
    except SQLAlchemyError as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "The upgrade request could not be saved."}) from exc
