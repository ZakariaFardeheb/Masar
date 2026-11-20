"""Scheduler-only API entry points."""

from __future__ import annotations

import hmac
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from rq import Retry
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.auth import CurrentUser, get_optional_current_user
from app.config import get_setting
from app.db import DatabaseUnavailable, get_engine
from app.jobs.queue import get_queue
from app.jobs.research import process_cost_research
from app.services.applications import run_daily_jobs


router = APIRouter(prefix="/internal/jobs", tags=["internal"])


@router.post("/daily")
def daily_job(
    x_cron_secret: str | None = Header(default=None, alias="X-Cron-Secret"),
    user: CurrentUser | None = Depends(get_optional_current_user),
):
    expected = get_setting("CRON_SECRET")
    if not expected:
        raise HTTPException(503, detail={"code": "CRON_NOT_CONFIGURED", "message": "Scheduled jobs are not configured."})
    cron_authorized = bool(x_cron_secret and hmac.compare_digest(x_cron_secret, expected))
    demo_admin = (get_setting("DEMO_MODE", "false") or "false").lower() == "true" and user is not None and user.role == "admin"
    if not (cron_authorized or demo_admin):
        raise HTTPException(401, detail={"code": "UNAUTHENTICATED", "message": "A valid cron secret is required."})
    try:
        return run_daily_jobs()
    except DatabaseUnavailable as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Daily jobs could not be completed."}) from exc


@router.post("/monthly")
def monthly_job(x_cron_secret: str | None = Header(default=None, alias="X-Cron-Secret")):
    expected = get_setting("CRON_SECRET")
    if not expected:
        raise HTTPException(503, detail={"code": "CRON_NOT_CONFIGURED", "message": "Scheduled jobs are not configured."})
    if not x_cron_secret or not hmac.compare_digest(x_cron_secret, expected):
        raise HTTPException(401, detail={"code": "UNAUTHENTICATED", "message": "A valid cron secret is required."})
    created = []
    try:
        with get_engine().begin() as connection:
            cities = connection.execute(
                text("SELECT DISTINCT i.country_code, i.city FROM programs p JOIN institutions i ON i.id=p.institution_id "
                     "WHERE p.status='published' AND (EXISTS (SELECT 1 FROM cost_items c WHERE c.country_code=i.country_code "
                     "AND lower(c.city)=lower(i.city) AND c.refreshed_at < now() - interval '30 days') "
                     "OR NOT EXISTS (SELECT 1 FROM cost_items c WHERE c.country_code=i.country_code AND lower(c.city)=lower(i.city)))")
            ).mappings().all()
            for city in cities:
                active = connection.execute(
                    text("SELECT 1 FROM cost_research_jobs WHERE country_code=:country AND lower(city)=lower(:city) "
                         "AND status IN ('queued','running') LIMIT 1"),
                    {"country": city["country_code"], "city": city["city"]},
                ).first()
                if active:
                    continue
                job_id = uuid4()
                connection.execute(
                    text("INSERT INTO cost_research_jobs (id,country_code,city,trigger,status) "
                         "VALUES (CAST(:id AS uuid),:country,:city,'scheduled','queued')"),
                    {"id": str(job_id), "country": city["country_code"], "city": city["city"]},
                )
                created.append((job_id, city["country_code"], city["city"]))
        queued = 0
        for job_id, country, city in created:
            try:
                get_queue().enqueue(process_cost_research, str(job_id), job_id=str(job_id), retry=Retry(max=2, interval=[30, 60]))
                queued += 1
            except Exception:
                with get_engine().begin() as connection:
                    connection.execute(text("UPDATE cost_research_jobs SET status='failed', error='QUEUE_UNAVAILABLE', finished_at=now() WHERE id=CAST(:id AS uuid)"), {"id": str(job_id)})
        return {"queued": queued, "cities": [{"country_code": country, "city": city} for _, country, city in created]}
    except SQLAlchemyError as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Monthly cost refresh could not be scheduled."}) from exc
