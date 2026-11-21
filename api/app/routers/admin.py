"""Admin catalogue, configuration, operations, and monitoring APIs."""

from __future__ import annotations

import hashlib
import json
import math
from datetime import date, datetime, timezone
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from rq import Retry
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.auth import CurrentUser, require_roles
from app.config import get_setting
from app.db import get_engine
from app.jobs.imports import process_program_import
from app.jobs.queue import get_queue
from app.jobs.research import process_cost_research
from app.services.agencies import trust_breakdown
from app.services.ai_cache import get_cached_json, set_cached_json
from app.services.storage import StorageUnavailable, remove_private_files, upload_private_file


router = APIRouter(prefix="/admin", tags=["admin"])
ADMIN = Depends(require_roles("admin"))
PlanName = Literal["free", "standard", "premium"]
PROGRAM_LEVEL = Literal["L1", "L3", "M1", "M2"]
PROGRAM_LANGUAGE = Literal["fr", "en", "de", "tr"]
AGENCY_SERVICES = {"orientation", "full_file", "visa_file", "housing"}
SIGNALS = {"rc_verified", "physical_office", "written_contract", "refund_policy", "published_prices", "verified_outcomes", "no_misleading_ads"}


class ProgramPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution: str = Field(min_length=1, max_length=250)
    country_code: str = Field(min_length=2, max_length=2)
    city: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=1, max_length=300)
    level: PROGRAM_LEVEL
    language: PROGRAM_LANGUAGE
    min_avg: float | None = Field(default=None, ge=0, le=20)
    required_lang_level: Literal["A1", "A2", "B1", "B2", "C1", "C2"] | None = None
    eligible_streams: list[str] = Field(default_factory=list)
    field_family: str | None = None
    tuition_eur: float = Field(default=0, ge=0)
    application_fee_eur: float = Field(default=0, ge=0)
    deadline: date | None = None
    intake: str | None = None
    source_url: str = Field(min_length=8)
    source_ref: str | None = None
    status: Literal["draft", "published", "archived"] = "draft"
    verified_at: datetime | None = None


class ProgramUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    institution: str | None = Field(default=None, min_length=1, max_length=250)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    city: str | None = Field(default=None, min_length=1, max_length=160)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    level: PROGRAM_LEVEL | None = None
    language: PROGRAM_LANGUAGE | None = None
    min_avg: float | None = Field(default=None, ge=0, le=20)
    required_lang_level: Literal["A1", "A2", "B1", "B2", "C1", "C2"] | None = None
    eligible_streams: list[str] | None = None
    field_family: str | None = None
    tuition_eur: float | None = Field(default=None, ge=0)
    application_fee_eur: float | None = Field(default=None, ge=0)
    deadline: date | None = None
    intake: str | None = None
    source_url: str | None = Field(default=None, min_length=8)
    source_ref: str | None = None
    status: Literal["draft", "published", "archived"] | None = None
    verified_at: datetime | None = None


class CostUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount_eur: float = Field(ge=0)
    amount_min: float | None = Field(default=None, ge=0)
    amount_max: float | None = Field(default=None, ge=0)
    note: str | None = Field(default=None, max_length=1000)


class FxOverride(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rate_dzd: float = Field(gt=0)
    rate_type: Literal["official", "market"] = "official"


class DocRequirementPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    country_code: str = Field(min_length=2, max_length=2)
    procedure: str = Field(min_length=1, max_length=160)
    level: PROGRAM_LEVEL
    doc_type: str = Field(min_length=1, max_length=100)
    translation_needed: bool = False
    notes: str | None = None


class ConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    values: dict[str, Any]


class PlanUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan: PlanName
    reason: str = Field(default="admin", max_length=200)


class AgencyServicePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service: Literal["orientation", "full_file", "visa_file", "housing"]
    price_dzd: int = Field(ge=0)
    published: bool = True


class AgencyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=240)
    wilaya_code: int
    commune: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    countries: list[str] = Field(default_factory=list)
    rc_number: str | None = None
    rc_verified: bool = False
    contacts: dict[str, Any] = Field(default_factory=dict)
    ad_texts: list[str] = Field(default_factory=list)
    services: list[AgencyServicePayload] = Field(default_factory=list)


class AgencySignalPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    signal: Literal["rc_verified", "physical_office", "written_contract", "refund_policy", "published_prices", "verified_outcomes", "no_misleading_ads"]
    status: Literal["ok", "warning", "missing"]
    evidence_url: str | None = None
    note: str | None = None


class AgencyOutcomePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    year: int = Field(ge=2000, le=2100)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    outcome: Literal["accepted", "rejected"]
    verified: bool = True


class SignalConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmed: bool


class ImportPublish(BaseModel):
    model_config = ConfigDict(extra="forbid")
    row_ids: list[UUID] = Field(min_length=1)


class ImportRowUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    values: dict[str, Any]
    sources: dict[str, str] | None = None
    action: Literal["new", "update", "skip"]


@router.post("/imports", status_code=202)
async def upload_program_import(
    file: UploadFile = File(...),
    week_of: date = Form(...),
    admin: CurrentUser = ADMIN,
) -> dict[str, Any]:
    filename = file.filename or "offers"
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in {"xlsx", "csv", "pdf", "docx"}:
        raise HTTPException(415, detail={"code": "UNSUPPORTED_FILE", "message": "Use XLSX, CSV, PDF, or DOCX."})
    content = await file.read(20 * 1024 * 1024 + 1)
    if not content or len(content) > 20 * 1024 * 1024:
        raise HTTPException(413, detail={"code": "FILE_TOO_LARGE", "message": "The maximum import size is 20 MB."})
    if extension == "xlsx" and not content.startswith(b"PK\x03\x04"):
        raise HTTPException(415, detail={"code": "UNSUPPORTED_FILE", "message": "The XLSX content is invalid."})
    if extension == "pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(415, detail={"code": "UNSUPPORTED_FILE", "message": "The PDF content is invalid."})
    import_id = uuid4()
    path = f"{admin.id}/{import_id}.{extension}"
    try:
        upload_private_file("imports", path, content, file.content_type or "application/octet-stream")
    except StorageUnavailable as exc:
        raise HTTPException(503, detail={"code": "STORAGE_UNAVAILABLE", "message": "The import file could not be stored."}) from exc
    try:
        with get_engine().begin() as connection:
            connection.execute(text("INSERT INTO program_imports (id, admin_id, file_path, file_name, file_type, week_of, status) "
                                     "VALUES (CAST(:id AS uuid), CAST(:admin AS uuid), :path, :name, :type, :week, 'queued')"),
                                {"id": str(import_id), "admin": admin.id, "path": path, "name": filename,
                                 "type": extension, "week": week_of})
            _audit(connection, admin.id, "program_import_create", str(import_id), {"file_name": filename, "week_of": week_of})
        get_queue().enqueue(process_program_import, str(import_id), job_id=str(import_id), job_timeout=600,
                            result_ttl=600, failure_ttl=86400, retry=Retry(max=2, interval=[30, 60]))
    except Exception as exc:
        try:
            remove_private_files("imports", [path])
        except StorageUnavailable:
            pass
        try:
            with get_engine().begin() as connection:
                connection.execute(text("UPDATE program_imports SET status='failed', error='QUEUE_UNAVAILABLE' WHERE id=CAST(:id AS uuid)"),
                                   {"id": str(import_id)})
        except SQLAlchemyError:
            pass
        raise HTTPException(503, detail={"code": "QUEUE_UNAVAILABLE", "message": "The import could not be queued."}) from exc
    return {"import_id": str(import_id), "status": "queued"}


@router.get("/imports/{import_id}")
def get_program_import(import_id: UUID, _admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            record = connection.execute(text("SELECT id, file_name, file_type, week_of, status::text AS status, rows_found, error, created_at "
                                             "FROM program_imports WHERE id=CAST(:id AS uuid)"), {"id": str(import_id)}).mappings().first()
            if not record:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Import not found."})
            rows = connection.execute(text("SELECT id, row_index, values, sources, match_program_id, action, review_status, errors "
                                            "FROM program_import_rows WHERE import_id=CAST(:id AS uuid) ORDER BY row_index"),
                                      {"id": str(import_id)}).mappings().all()
            return {"import_id": str(import_id), **dict(record), "rows": [dict(row) for row in rows]}
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.patch("/imports/{import_id}/rows/{row_id}")
def patch_import_row(import_id: UUID, row_id: UUID, payload: ImportRowUpdate, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            old = connection.execute(text("SELECT * FROM program_import_rows WHERE id=CAST(:row AS uuid) AND import_id=CAST(:import AS uuid) FOR UPDATE"),
                                     {"row": str(row_id), "import": str(import_id)}).mappings().first()
            if not old:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Import row not found."})
            row = connection.execute(text("UPDATE program_import_rows SET values=CAST(:values AS jsonb), sources=CAST(:sources AS jsonb), "
                                          "action=:action, review_status='approved', errors='[]'::jsonb "
                                          "WHERE id=CAST(:row AS uuid) RETURNING id, row_index, values, sources, match_program_id, action, review_status, errors"),
                                     {"row": str(row_id), "values": json.dumps(payload.values, ensure_ascii=False),
                                      "sources": json.dumps(payload.sources or {}, ensure_ascii=False), "action": payload.action}).mappings().one()
            _audit(connection, admin.id, "program_import_row_update", str(row_id), {"old": dict(old), "new": dict(row)})
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


def _validate_import_values(values: dict[str, Any]) -> list[str]:
    required = ("institution", "country", "city", "title", "level", "language", "source_url")
    errors = [f"{key} is required" for key in required if not values.get(key)]
    if values.get("level") not in {"L1", "L3", "M1", "M2"}:
        errors.append("level is invalid")
    if values.get("language") not in {"fr", "en", "de", "tr"}:
        errors.append("language is invalid")
    if values.get("country") and (len(str(values["country"])) != 2 or not str(values["country"]).isalpha()):
        errors.append("country must be a two-letter code")
    if values.get("source_url") and not str(values["source_url"]).startswith(("https://", "http://")):
        errors.append("source_url must be an http(s) URL")
    if values.get("deadline"):
        try:
            date.fromisoformat(str(values["deadline"])[:10])
        except ValueError:
            errors.append("deadline must be an ISO date")
    for field in ("tuition_eur", "application_fee_eur", "min_avg"):
        if field in values and values[field] is not None:
            try:
                if float(values[field]) < 0 or (field == "min_avg" and float(values[field]) > 20):
                    errors.append(f"{field} is outside its valid range")
            except (TypeError, ValueError):
                errors.append(f"{field} must be numeric")
    return errors


@router.post("/imports/{import_id}/publish")
def publish_import(import_id: UUID, payload: ImportPublish, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    cities_to_research: set[tuple[str, str]] = set()
    published = 0
    research_jobs: list[tuple[UUID, str, str]] = []
    try:
        with get_engine().begin() as connection:
            for row_id in list(dict.fromkeys(payload.row_ids)):
                row = connection.execute(text("SELECT id, row_index, values, sources, action, errors, review_status "
                                              "FROM program_import_rows WHERE id=CAST(:row AS uuid) AND import_id=CAST(:import AS uuid) FOR UPDATE"),
                                         {"row": str(row_id), "import": str(import_id)}).mappings().first()
                if not row:
                    raise HTTPException(404, detail={"code": "NOT_FOUND", "message": f"Import row {row_id} not found."})
                if row["action"] == "skip" or row["review_status"] == "rejected":
                    continue
                values = dict(row["values"])
                errors = [*(row["errors"] or []), *_validate_import_values(values)]
                if errors:
                    raise HTTPException(409, detail={"code": "IMPORT_ROW_INVALID", "message": "Selected import row has validation errors.",
                                                      "details": {"row_id": str(row_id), "errors": errors}})
                country_code = str(values["country"]).upper()
                country_exists = connection.execute(text("SELECT 1 FROM countries WHERE code=:code"), {"code": country_code}).first()
                if not country_exists:
                    raise HTTPException(409, detail={"code": "IMPORT_ROW_INVALID", "message": "Country is not in the catalogue.", "details": {"row_id": str(row_id)}})
                institution_id = _institution_id(connection, values["institution"], values["city"], country_code)
                source_ref = json.dumps(row["sources"] or {}, ensure_ascii=False)
                program = connection.execute(
                    text("INSERT INTO programs (institution_id, title, level, language, min_avg, required_lang_level, eligible_streams, "
                         "field_family, tuition_eur, application_fee_eur, deadline, intake, source_url, source_ref, verified_at, status, import_id) "
                         "VALUES (CAST(:institution AS uuid), :title, :level, :language, :min_avg, :required_lang_level, :eligible_streams, "
                         ":field_family, :tuition, :fee, :deadline, :intake, :source_url, :source_ref, now(), 'published', CAST(:import AS uuid)) "
                         "ON CONFLICT (institution_id, title, level) DO UPDATE SET language=EXCLUDED.language, min_avg=EXCLUDED.min_avg, "
                         "required_lang_level=EXCLUDED.required_lang_level, eligible_streams=EXCLUDED.eligible_streams, field_family=EXCLUDED.field_family, "
                         "tuition_eur=EXCLUDED.tuition_eur, application_fee_eur=EXCLUDED.application_fee_eur, deadline=EXCLUDED.deadline, "
                         "intake=EXCLUDED.intake, source_url=EXCLUDED.source_url, source_ref=EXCLUDED.source_ref, verified_at=now(), status='published', "
                         "import_id=EXCLUDED.import_id, updated_at=now() "
                         "RETURNING id"),
                    {"institution": str(institution_id), "title": values["title"], "level": values["level"], "language": values["language"],
                     "min_avg": values.get("min_avg"), "required_lang_level": values.get("required_lang_level"),
                     "eligible_streams": values.get("eligible_streams") or [], "field_family": values.get("field_family"),
                     "tuition": values.get("tuition_eur") or 0, "fee": values.get("application_fee_eur") or 0,
                     "deadline": values.get("deadline"), "intake": values.get("intake"), "source_url": values["source_url"],
                     "source_ref": source_ref, "import": str(import_id)},
                ).scalar_one()
                connection.execute(text("UPDATE program_import_rows SET match_program_id=CAST(:program AS uuid), review_status='published' WHERE id=CAST(:row AS uuid)"),
                                   {"program": str(program), "row": str(row_id)})
                published += 1
                cities_to_research.add((country_code, str(values["city"])))
                _audit(connection, admin.id, "program_publish", str(program), {"import_id": str(import_id), "row_id": str(row_id), "source_ref": source_ref})
            for country_code, city in cities_to_research:
                has_city_costs = connection.execute(text("SELECT 1 FROM cost_items WHERE country_code=:country AND lower(city)=lower(:city) LIMIT 1"),
                                                    {"country": country_code, "city": city}).first()
                if not has_city_costs:
                    job_id = uuid4()
                    connection.execute(text("INSERT INTO cost_research_jobs (id, country_code, city, trigger, status) "
                                             "VALUES (CAST(:id AS uuid), :country, :city, 'new_program', 'queued')"),
                                       {"id": str(job_id), "country": country_code, "city": city})
                    research_jobs.append((job_id, country_code, city))
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc

    queued = []
    for job_id, country_code, city in research_jobs:
        try:
            get_queue().enqueue(process_cost_research, str(job_id), job_id=str(job_id), retry=Retry(max=2, interval=[30, 60]))
            queued.append({"country_code": country_code, "city": city})
        except Exception:
            try:
                with get_engine().begin() as connection:
                    connection.execute(text("UPDATE cost_research_jobs SET status='failed', error='QUEUE_UNAVAILABLE', finished_at=now() WHERE id=CAST(:id AS uuid)"), {"id": str(job_id)})
            except SQLAlchemyError:
                pass
    return {"published": published, "new_cities_queued": queued}


def _http_db(exc: Exception) -> HTTPException:
    return HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Admin data is temporarily unavailable."})


def _audit(connection: Any, actor_id: str, action: str, target: str | None, meta: dict[str, Any]) -> None:
    connection.execute(
        text("INSERT INTO audit_logs (actor_id, action, target, meta) VALUES (CAST(:actor AS uuid), :action, :target, CAST(:meta AS jsonb))"),
        {"actor": actor_id, "action": action, "target": target, "meta": json.dumps(meta, ensure_ascii=False, default=str)},
    )


def _refresh_agency_trust(connection: Any, agency_id: UUID) -> int:
    rows = connection.execute(text("SELECT signal, status::text AS status, evidence_url, note, ai_flag, admin_confirmed "
                                   "FROM agency_signals WHERE agency_id=CAST(:id AS uuid)"), {"id": str(agency_id)}).mappings().all()
    outcome_count = int(connection.execute(text("SELECT count(*) FROM agency_outcomes WHERE agency_id=CAST(:id AS uuid) AND verified=true"),
                                           {"id": str(agency_id)}).scalar_one())
    signals = [dict(row) for row in rows]
    agency = connection.execute(text("SELECT rc_verified FROM agencies WHERE id=CAST(:id AS uuid)"), {"id": str(agency_id)}).mappings().first()
    if agency and agency["rc_verified"] and not any(item["signal"] == "rc_verified" for item in signals):
        signals.append({"signal": "rc_verified", "status": "ok", "ai_flag": False, "admin_confirmed": True})
    score, _, _ = trust_breakdown(signals, outcome_count)
    connection.execute(text("UPDATE agencies SET trust_score=:score WHERE id=CAST(:id AS uuid)"), {"id": str(agency_id), "score": score})
    return score


def _institution_id(connection: Any, name: str, city: str, country_code: str) -> UUID:
    row = connection.execute(
        text("INSERT INTO institutions (name, city, country_code) VALUES (:name, :city, :country) "
             "ON CONFLICT (name, city) DO UPDATE SET country_code = EXCLUDED.country_code RETURNING id"),
        {"name": name.strip(), "city": city.strip(), "country": country_code.upper()},
    ).scalar_one()
    return row


def _program_values(payload: dict[str, Any]) -> dict[str, Any]:
    payload = dict(payload)
    payload["country_code"] = str(payload["country_code"]).upper()
    if payload.get("source_url") and not payload["source_url"].startswith(("https://", "http://")):
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "source_url must be an http(s) URL."})
    if payload.get("status") == "published" and (not payload.get("source_url") or not payload.get("verified_at")):
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Publishing requires a source URL and verification date."})
    return payload


@router.get("/setup")
def setup_readiness(_admin: CurrentUser = ADMIN) -> dict[str, Any]:
    checks = []
    try:
        with get_engine().connect() as connection:
            queries = {
                "countries": ("SELECT count(*) FROM countries", 1),
                "exchange_rate": ("SELECT count(*) FROM fx_rates WHERE currency = 'EUR'", 1),
                "fallback_costs": ("SELECT count(*) FROM cost_items WHERE origin = 'seed'", 1),
                "document_requirements": ("SELECT count(*) FROM doc_requirements", 1),
                "trusted_sources": ("SELECT count(*) FROM trusted_sources WHERE active=true", 1),
                "matching_configuration": ("SELECT count(*) FROM matching_config WHERE key IN ('weights','bands','agency_margin','fair_use','field_families')", 5),
                "agencies": ("SELECT count(*) FROM agencies", 1),
            }
            for key, (query, minimum) in queries.items():
                count = int(connection.execute(text(query)).scalar_one())
                checks.append({"key": key, "status": "ok" if count >= minimum else "missing", "count": count})
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc
    for key, present in (("database_url", bool(get_setting("DATABASE_URL"))), ("redis_url", bool(get_setting("REDIS_URL"))),
                         ("supabase_storage_key", bool(get_setting("SUPABASE_SERVICE_KEY")))):
        checks.append({"key": key, "status": "ok" if present else "missing"})
    labels = {
        "countries": "Pays et procédures",
        "exchange_rate": "Taux de change",
        "fallback_costs": "Coûts de repli par ville",
        "document_requirements": "Listes de pièces",
        "trusted_sources": "Liste blanche des sources",
        "matching_configuration": "Configuration du matching",
        "agencies": "Agences importées",
        "database_url": "Base de données",
        "redis_url": "Redis",
        "supabase_storage_key": "Stockage Supabase",
    }
    items = [{"key": check["key"], "label": labels.get(check["key"], check["key"]), "ready": check["status"] == "ok"} for check in checks]
    return {"ready": all(check["status"] == "ok" for check in checks), "checks": checks, "items": items}


@router.get("/programs")
def list_program_catalogue(
    status: Literal["draft", "published", "archived"] | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    _admin: CurrentUser = ADMIN,
) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(
                text("SELECT p.*, i.name AS institution, i.city, i.country_code, "
                     "(p.verified_at < now() - interval '7 days') AS stale "
                     "FROM programs p JOIN institutions i ON i.id = p.institution_id "
                     "WHERE (CAST(:status AS text) IS NULL OR p.status::text = CAST(:status AS text)) "
                     "ORDER BY CASE WHEN p.deadline BETWEEN CURRENT_DATE AND CURRENT_DATE + 30 THEN 0 "
                     "WHEN p.verified_at < now() - interval '7 days' THEN 1 ELSE 2 END, "
                     "p.deadline NULLS LAST, p.verified_at ASC LIMIT :limit OFFSET :offset"),
                {"status": status, "limit": limit, "offset": offset},
            ).mappings().all()
            return {"items": [dict(row) for row in rows]}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/programs/{program_id}")
def get_program(program_id: UUID, _admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    "SELECT p.*, i.name AS institution, i.city, i.country_code, "
                    "(p.verified_at < now() - interval '7 days') AS stale "
                    "FROM programs p JOIN institutions i ON i.id = p.institution_id "
                    "WHERE p.id = CAST(:id AS uuid)"
                ),
                {"id": str(program_id)},
            ).mappings().first()
            if not row:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Programme not found."})
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.post("/programs", status_code=201)
def create_program(payload: ProgramPayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    values = _program_values(payload.model_dump())
    try:
        with get_engine().begin() as connection:
            institution_id = _institution_id(connection, values.pop("institution"), values.pop("city"), values.pop("country_code"))
            values["institution_id"] = institution_id
            values["verified_at"] = values["verified_at"] or datetime.now(timezone.utc)
            fields = list(values)
            params = {field: values[field] for field in fields}
            placeholders = ["CAST(:status AS program_status)" if field == "status" else f":{field}" for field in fields]
            row = connection.execute(
                text("INSERT INTO programs (" + ", ".join(fields) + ") VALUES (" + ", ".join(placeholders) + ") "
                     "RETURNING id, status::text AS status, title, verified_at"), params,
            ).mappings().one()
            _audit(connection, admin.id, "program_create", str(row["id"]), values)
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.put("/programs/{program_id}")
def update_program(program_id: UUID, payload: ProgramUpdate, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Provide programme fields to update."})
    if "source_url" in changes and changes["source_url"] and not changes["source_url"].startswith(("https://", "http://")):
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "source_url must be an http(s) URL."})
    try:
        with get_engine().begin() as connection:
            existing = connection.execute(text("SELECT p.*, i.name AS institution, i.city, i.country_code "
                                               "FROM programs p JOIN institutions i ON i.id = p.institution_id "
                                               "WHERE p.id = CAST(:id AS uuid) FOR UPDATE OF p"), {"id": str(program_id)}).mappings().first()
            if not existing:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Programme not found."})
            merged = dict(existing)
            merged.update(changes)
            if merged.get("status") == "published" and (not merged.get("source_url") or not merged.get("verified_at")):
                raise HTTPException(400, detail={"code": "VALIDATION", "message": "Publishing requires a source URL and verification date."})
            if {"institution", "city", "country_code"} & set(changes):
                institution_id = _institution_id(connection, merged["institution"], merged["city"], str(merged["country_code"]).upper())
                changes["institution_id"] = institution_id
                for key in ("institution", "city", "country_code"):
                    changes.pop(key, None)
            if merged.get("status") == "published" and "verified_at" not in changes:
                changes["verified_at"] = datetime.now(timezone.utc)
            assignments = []
            params = {"id": str(program_id)}
            for key, value in changes.items():
                assignments.append(f"{key} = CAST(:{key} AS program_status)" if key == "status" else f"{key} = :{key}")
                params[key] = value
            assignments.append("updated_at = now()")
            row = connection.execute(text("UPDATE programs SET " + ", ".join(assignments) + " WHERE id = CAST(:id AS uuid) "
                                          "RETURNING id, status::text AS status, title, verified_at"), params).mappings().one()
            _audit(connection, admin.id, "program_update", str(program_id), {"old": dict(existing), "new": changes})
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/costs")
def list_cost_catalogue(country: str | None = None, city: str | None = None, _admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT * FROM cost_items WHERE (CAST(:country AS text) IS NULL OR country_code = CAST(:country AS text)) "
                                           "AND (CAST(:city AS text) IS NULL OR lower(city) = lower(CAST(:city AS text))) ORDER BY country_code, city, category, scenario"),
                                      {"country": country.upper() if country else None, "city": city}).mappings().all()
            fx_row = connection.execute(
                text("SELECT rate_dzd, rate_type, source, fetched_at FROM fx_rates ORDER BY fetched_at DESC LIMIT 1")
            ).mappings().first()
            history = [float(value) for value in connection.execute(
                text("SELECT rate_dzd FROM fx_rates ORDER BY fetched_at DESC LIMIT 7")
            ).scalars().all()]
            history.reverse()
            queued = int(connection.execute(
                text("SELECT count(*) FROM cost_research_jobs WHERE status='queued'")
            ).scalar_one())
            thin = int(connection.execute(
                text("SELECT count(*) FROM cost_items WHERE needs_review=true")
            ).scalar_one())
            cities = int(connection.execute(
                text("SELECT count(DISTINCT city) FROM cost_items WHERE city IS NOT NULL")
            ).scalar_one())
            sources = connection.execute(
                text("SELECT domain, kind, active FROM trusted_sources ORDER BY domain")
            ).mappings().all()
            fx = dict(fx_row) if fx_row else {
                "rate_dzd": 0,
                "rate_type": "official",
                "source": "api",
                "fetched_at": datetime.now(timezone.utc).isoformat(),
            }
            fx["history"] = history
            return {
                "fx": fx,
                "kpis": {"cities": cities, "queued": queued, "thin": thin, "jumps": 0},
                "thin_alert": None,
                "cities": [],
                "trusted_sources": [
                    {"domain": source["domain"], "scope": source["kind"], "active": source["active"]}
                    for source in sources
                ],
                "items": [dict(row) for row in rows],
            }
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.put("/costs/{cost_id}")
def correct_cost(cost_id: UUID, payload: CostUpdate, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    if payload.amount_min is not None and payload.amount_min > payload.amount_eur:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "amount_min cannot exceed amount_eur."})
    if payload.amount_max is not None and payload.amount_max < payload.amount_eur:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "amount_max cannot be below amount_eur."})
    try:
        with get_engine().begin() as connection:
            old = connection.execute(text("SELECT * FROM cost_items WHERE id = CAST(:id AS uuid) FOR UPDATE"), {"id": str(cost_id)}).mappings().first()
            if not old:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Cost item not found."})
            row = connection.execute(text("UPDATE cost_items SET amount_eur = :amount, amount_min = :min, amount_max = :max, "
                                           "origin = 'admin', admin_verified = true, needs_review = false, refreshed_at = now() "
                                           "WHERE id = CAST(:id AS uuid) RETURNING *"),
                                      {"id": str(cost_id), "amount": payload.amount_eur, "min": payload.amount_min,
                                       "max": payload.amount_max}).mappings().one()
            _audit(connection, admin.id, "cost_correction", str(cost_id), {"old": dict(old), "new": dict(row), "note": payload.note})
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.post("/costs/refresh", status_code=202)
def refresh_costs(country_code: str, city: str, trigger: Literal["manual"] = "manual", admin: CurrentUser = ADMIN) -> dict[str, Any]:
    job_id = uuid4()
    try:
        with get_engine().begin() as connection:
            exists = connection.execute(text("SELECT 1 FROM countries WHERE code = :country"), {"country": country_code.upper()}).first()
            if not exists:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Country not found."})
            connection.execute(text("INSERT INTO cost_research_jobs (id, country_code, city, trigger, status) "
                                     "VALUES (CAST(:id AS uuid), :country, :city, :trigger, 'queued')"),
                                {"id": str(job_id), "country": country_code.upper(), "city": city, "trigger": trigger})
            _audit(connection, admin.id, "cost_research_start", str(job_id), {"country_code": country_code.upper(), "city": city})
        get_queue().enqueue(process_cost_research, str(job_id), job_id=str(job_id), retry=Retry(max=2, interval=[30, 60]))
        return {"job_id": str(job_id), "status": "queued"}
    except HTTPException:
        raise
    except Exception as exc:
        try:
            with get_engine().begin() as connection:
                connection.execute(text("UPDATE cost_research_jobs SET status='failed', error='QUEUE_UNAVAILABLE', finished_at=now() WHERE id=CAST(:id AS uuid)"), {"id": str(job_id)})
        except SQLAlchemyError:
            pass
        raise HTTPException(503, detail={"code": "QUEUE_UNAVAILABLE", "message": "Cost research could not be queued."}) from exc


@router.get("/trusted-sources")
def trusted_sources(_admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT * FROM trusted_sources ORDER BY domain, city NULLS FIRST")).mappings().all()
            return {"items": [dict(row) for row in rows]}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


class TrustedSourcePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    domain: str = Field(min_length=3, max_length=253)
    kind: Literal["renting", "student_housing", "insurance"]
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    city: str | None = None
    active: bool = True


@router.post("/trusted-sources", status_code=201)
def add_trusted_source(payload: TrustedSourcePayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    domain = payload.domain.lower().removeprefix("www.")
    if "/" in domain or " " in domain:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Provide a domain without a URL path."})
    try:
        with get_engine().begin() as connection:
            row = connection.execute(text("INSERT INTO trusted_sources (domain, kind, country_code, city, active) "
                                          "VALUES (:domain, :kind, :country, :city, :active) RETURNING *"),
                                     {"domain": domain, "kind": payload.kind, "country": payload.country_code.upper() if payload.country_code else None,
                                      "city": payload.city, "active": payload.active}).mappings().one()
            _audit(connection, admin.id, "trusted_source_create", str(row["id"]), dict(row))
            return dict(row)
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.put("/trusted-sources/{source_id}")
def update_trusted_source(source_id: UUID, payload: TrustedSourcePayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            old = connection.execute(text("SELECT * FROM trusted_sources WHERE id=CAST(:id AS uuid) FOR UPDATE"), {"id": str(source_id)}).mappings().first()
            if not old:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Trusted source not found."})
            row = connection.execute(text("UPDATE trusted_sources SET domain=:domain, kind=:kind, country_code=:country, city=:city, active=:active "
                                          "WHERE id=CAST(:id AS uuid) RETURNING *"),
                                     {"id": str(source_id), "domain": payload.domain.lower().removeprefix("www."), "kind": payload.kind,
                                      "country": payload.country_code.upper() if payload.country_code else None, "city": payload.city, "active": payload.active}).mappings().one()
            _audit(connection, admin.id, "trusted_source_update", str(source_id), {"old": dict(old), "new": dict(row)})
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.delete("/trusted-sources/{source_id}", status_code=204)
def delete_trusted_source(source_id: UUID, admin: CurrentUser = ADMIN) -> None:
    try:
        with get_engine().begin() as connection:
            row = connection.execute(text("DELETE FROM trusted_sources WHERE id=CAST(:id AS uuid) RETURNING domain"), {"id": str(source_id)}).first()
            if not row:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Trusted source not found."})
            _audit(connection, admin.id, "trusted_source_delete", str(source_id), {"domain": row[0]})
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/fx")
def fx_history(limit: int = Query(100, ge=1, le=500), _admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT * FROM fx_rates WHERE currency='EUR' ORDER BY fetched_at DESC LIMIT :limit"), {"limit": limit}).mappings().all()
            return {"items": [dict(row) for row in rows]}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.post("/fx/override")
@router.put("/fx/override")
def override_fx(payload: FxOverride, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            old = connection.execute(text("SELECT rate_dzd, rate_type, source, fetched_at FROM fx_rates WHERE currency='EUR' ORDER BY fetched_at DESC LIMIT 1")).mappings().first()
            row = connection.execute(text("INSERT INTO fx_rates (currency, rate_dzd, rate_type, source, is_override) "
                                          "VALUES ('EUR', :rate, :type, 'admin', true) RETURNING *"),
                                     {"rate": payload.rate_dzd, "type": payload.rate_type}).mappings().one()
            _audit(connection, admin.id, "fx_override", str(row["id"]), {"old": dict(old) if old else None, "new": dict(row)})
            return dict(row)
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/doc-requirements")
def list_doc_requirements(_admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT * FROM doc_requirements ORDER BY country_code, procedure, level, doc_type")).mappings().all()
            return {"items": [dict(row) for row in rows]}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.post("/doc-requirements", status_code=201)
def add_doc_requirement(payload: DocRequirementPayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            row = connection.execute(text("INSERT INTO doc_requirements (country_code, procedure, level, doc_type, translation_needed, notes) "
                                          "VALUES (:country, :procedure, :level, :doc_type, :translation, :notes) RETURNING *"),
                                     {"country": payload.country_code.upper(), "procedure": payload.procedure, "level": payload.level,
                                      "doc_type": payload.doc_type, "translation": payload.translation_needed, "notes": payload.notes}).mappings().one()
            _audit(connection, admin.id, "doc_requirement_create", str(row["id"]), dict(row))
            return dict(row)
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.put("/doc-requirements/{requirement_id}")
def edit_doc_requirement(requirement_id: UUID, payload: DocRequirementPayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            old = connection.execute(text("SELECT * FROM doc_requirements WHERE id=CAST(:id AS uuid) FOR UPDATE"), {"id": str(requirement_id)}).mappings().first()
            if not old:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Requirement not found."})
            row = connection.execute(text("UPDATE doc_requirements SET country_code=:country, procedure=:procedure, level=:level, doc_type=:doc_type, "
                                          "translation_needed=:translation, notes=:notes WHERE id=CAST(:id AS uuid) RETURNING *"),
                                     {"id": str(requirement_id), "country": payload.country_code.upper(), "procedure": payload.procedure,
                                      "level": payload.level, "doc_type": payload.doc_type, "translation": payload.translation_needed,
                                      "notes": payload.notes}).mappings().one()
            _audit(connection, admin.id, "doc_requirement_update", str(requirement_id), {"old": dict(old), "new": dict(row)})
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.delete("/doc-requirements/{requirement_id}", status_code=204)
def remove_doc_requirement(requirement_id: UUID, admin: CurrentUser = ADMIN) -> None:
    try:
        with get_engine().begin() as connection:
            row = connection.execute(text("DELETE FROM doc_requirements WHERE id=CAST(:id AS uuid) RETURNING doc_type"), {"id": str(requirement_id)}).first()
            if not row:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Requirement not found."})
            _audit(connection, admin.id, "doc_requirement_delete", str(requirement_id), {"doc_type": row[0]})
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/config")
def get_matching_config(_admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT key, value, updated_at FROM matching_config ORDER BY key")).mappings().all()
            return {"items": [dict(row) for row in rows]}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


def _validate_config(key: str, value: Any) -> None:
    if key == "weights":
        keys = {"avg", "lang", "budget", "field", "prefs"}
        if not isinstance(value, dict) or set(value) != keys or any(not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in value.values()) or sum(value.values()) <= 0:
            raise HTTPException(400, detail={"code": "VALIDATION", "message": "Matching weights are invalid."})
    elif key == "bands":
        thresholds = (value.get("medium"), value.get("high")) if isinstance(value, dict) else (None, None)
        if not isinstance(value, dict) or any(not isinstance(item, (int, float)) or not math.isfinite(item) for item in thresholds) or not 0 <= thresholds[0] < thresholds[1] <= 100:
            raise HTTPException(400, detail={"code": "VALIDATION", "message": "Chance thresholds are invalid."})
    elif key == "agency_margin":
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 2:
            raise HTTPException(400, detail={"code": "VALIDATION", "message": "Agency margin must be between 0 and 2."})
    elif key == "fair_use":
        if not isinstance(value, dict) or any(not isinstance(v, int) or v < 1 for v in value.values()):
            raise HTTPException(400, detail={"code": "VALIDATION", "message": "Fair-use limits must be positive integers."})
    elif key in {"field_families", "cost_research"}:
        if not isinstance(value, dict):
            raise HTTPException(400, detail={"code": "VALIDATION", "message": f"{key} must be an object."})
        if key == "cost_research" and (not isinstance(value.get("min_offers", 5), int) or value.get("min_offers", 5) < 5):
            raise HTTPException(400, detail={"code": "VALIDATION", "message": "Cost research must require at least five offers."})
    elif key == "agency_min_trust":
        if not isinstance(value, int) or not 0 <= value <= 100:
            raise HTTPException(400, detail={"code": "VALIDATION", "message": "Minimum trust must be from 0 to 100."})
    else:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": f"Unsupported matching configuration: {key}."})


@router.put("/config")
def update_matching_config(payload: ConfigUpdate, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    if not payload.values:
        raise HTTPException(400, detail={"code": "VALIDATION", "message": "Provide at least one setting."})
    for key, value in payload.values.items():
        _validate_config(key, value)
    try:
        with get_engine().begin() as connection:
            changes = {}
            for key, value in payload.values.items():
                old = connection.execute(text("SELECT value FROM matching_config WHERE key=:key FOR UPDATE"), {"key": key}).scalar_one_or_none()
                connection.execute(text("INSERT INTO matching_config (key, value, updated_by) VALUES (:key, CAST(:value AS jsonb), CAST(:admin AS uuid)) "
                                         "ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value, updated_by=EXCLUDED.updated_by, updated_at=now()"),
                                   {"key": key, "value": json.dumps(value), "admin": admin.id})
                changes[key] = {"old": old, "new": value}
            _audit(connection, admin.id, "matching_config_update", None, changes)
            return {"updated": list(payload.values)}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/agencies")
def admin_agencies(_admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT a.*, w.name AS wilaya FROM agencies a JOIN wilayas w ON w.code=a.wilaya_code ORDER BY a.name")).mappings().all()
            items = []
            for row in rows:
                item = dict(row)
                item["services"] = [dict(service) for service in connection.execute(
                    text("SELECT service, price_dzd, published FROM agency_services WHERE agency_id=CAST(:id AS uuid) ORDER BY service"),
                    {"id": str(item["id"])}).mappings()]
                item["signals"] = [dict(signal) for signal in connection.execute(
                    text("SELECT id, signal, status::text AS status, evidence_url, note, ai_flag, admin_confirmed, checked_at "
                         "FROM agency_signals WHERE agency_id=CAST(:id AS uuid) ORDER BY signal, checked_at DESC"),
                    {"id": str(item["id"])}).mappings()]
                items.append(item)
            return {"items": items}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


def _save_agency_services(connection: Any, agency_id: UUID, services: list[AgencyServicePayload]) -> None:
    connection.execute(text("DELETE FROM agency_services WHERE agency_id=CAST(:id AS uuid)"), {"id": str(agency_id)})
    for service in services:
        connection.execute(text("INSERT INTO agency_services (agency_id, service, price_dzd, published) "
                                "VALUES (CAST(:id AS uuid), :service, :price, :published)"),
                           {"id": str(agency_id), "service": service.service, "price": service.price_dzd, "published": service.published})


@router.post("/agencies", status_code=201)
def add_agency(payload: AgencyPayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            agency_id = connection.execute(
                text("INSERT INTO agencies (name, wilaya_code, commune, lat, lng, countries, rc_number, rc_verified, contacts, ad_texts) "
                     "VALUES (:name, :wilaya, :commune, :lat, :lng, :countries, :rc_number, :rc_verified, CAST(:contacts AS jsonb), :ads) RETURNING id"),
                {"name": payload.name, "wilaya": payload.wilaya_code, "commune": payload.commune, "lat": payload.lat, "lng": payload.lng,
                 "countries": [item.upper() for item in payload.countries], "rc_number": payload.rc_number, "rc_verified": payload.rc_verified,
                 "contacts": json.dumps(payload.contacts, ensure_ascii=False), "ads": payload.ad_texts},
            ).scalar_one()
            _save_agency_services(connection, agency_id, payload.services)
            _refresh_agency_trust(connection, agency_id)
            _audit(connection, admin.id, "agency_create", str(agency_id), payload.model_dump())
            return {"agency_id": str(agency_id), "name": payload.name}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/agencies/{agency_id}")
def get_admin_agency(agency_id: UUID, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    result = admin_agencies(admin)
    agency = next((item for item in result["items"] if str(item["id"]) == str(agency_id)), None)
    if not agency:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Agency not found."})
    return agency


@router.put("/agencies/{agency_id}")
def edit_agency(agency_id: UUID, payload: AgencyPayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            old = connection.execute(text("SELECT * FROM agencies WHERE id=CAST(:id AS uuid) FOR UPDATE"), {"id": str(agency_id)}).mappings().first()
            if not old:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Agency not found."})
            connection.execute(
                text("UPDATE agencies SET name=:name, wilaya_code=:wilaya, commune=:commune, lat=:lat, lng=:lng, countries=:countries, "
                     "rc_number=:rc_number, rc_verified=:rc_verified, contacts=CAST(:contacts AS jsonb), ad_texts=:ads, last_verified_at=now() "
                     "WHERE id=CAST(:id AS uuid)"),
                {"id": str(agency_id), "name": payload.name, "wilaya": payload.wilaya_code, "commune": payload.commune,
                 "lat": payload.lat, "lng": payload.lng, "countries": [item.upper() for item in payload.countries],
                 "rc_number": payload.rc_number, "rc_verified": payload.rc_verified,
                 "contacts": json.dumps(payload.contacts, ensure_ascii=False), "ads": payload.ad_texts},
            )
            _save_agency_services(connection, agency_id, payload.services)
            _refresh_agency_trust(connection, agency_id)
            _audit(connection, admin.id, "agency_update", str(agency_id), {"old": dict(old), "new": payload.model_dump()})
            return {"agency_id": str(agency_id), "name": payload.name}
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.post("/agencies/{agency_id}/signals", status_code=201)
def add_agency_signal(agency_id: UUID, payload: AgencySignalPayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            exists = connection.execute(text("SELECT 1 FROM agencies WHERE id=CAST(:id AS uuid)"), {"id": str(agency_id)}).first()
            if not exists:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Agency not found."})
            row = connection.execute(text("INSERT INTO agency_signals (agency_id, signal, status, evidence_url, note, ai_flag, admin_confirmed) "
                                          "VALUES (CAST(:id AS uuid), :signal, CAST(:status AS signal_status), :evidence, :note, false, true) RETURNING *"),
                                     {"id": str(agency_id), "signal": payload.signal, "status": payload.status,
                                      "evidence": payload.evidence_url, "note": payload.note}).mappings().one()
            if payload.signal == "rc_verified":
                connection.execute(text("UPDATE agencies SET rc_verified=:verified WHERE id=CAST(:id AS uuid)"), {"id": str(agency_id), "verified": payload.status == "ok"})
            _refresh_agency_trust(connection, agency_id)
            _audit(connection, admin.id, "agency_signal_create", str(row["id"]), dict(row))
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.put("/agencies/{agency_id}/signals/{signal_id}")
def edit_agency_signal(agency_id: UUID, signal_id: UUID, payload: AgencySignalPayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            old = connection.execute(text("SELECT * FROM agency_signals WHERE id=CAST(:sid AS uuid) AND agency_id=CAST(:aid AS uuid) FOR UPDATE"),
                                     {"sid": str(signal_id), "aid": str(agency_id)}).mappings().first()
            if not old:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Agency signal not found."})
            row = connection.execute(text("UPDATE agency_signals SET signal=:signal, status=CAST(:status AS signal_status), evidence_url=:evidence, "
                                          "note=:note, ai_flag=false, admin_confirmed=true, checked_at=now() "
                                          "WHERE id=CAST(:sid AS uuid) RETURNING *"),
                                     {"sid": str(signal_id), "signal": payload.signal, "status": payload.status,
                                      "evidence": payload.evidence_url, "note": payload.note}).mappings().one()
            if payload.signal == "rc_verified":
                connection.execute(text("UPDATE agencies SET rc_verified=:verified WHERE id=CAST(:id AS uuid)"), {"id": str(agency_id), "verified": payload.status == "ok"})
            _refresh_agency_trust(connection, agency_id)
            _audit(connection, admin.id, "agency_signal_update", str(signal_id), {"old": dict(old), "new": dict(row)})
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.post("/agencies/{agency_id}/outcomes", status_code=201)
def add_agency_outcome(agency_id: UUID, payload: AgencyOutcomePayload, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            row = connection.execute(text("INSERT INTO agency_outcomes (agency_id, year, country_code, outcome, verified) "
                                          "SELECT CAST(:id AS uuid), :year, :country, :outcome, :verified "
                                          "WHERE EXISTS (SELECT 1 FROM agencies WHERE id=CAST(:id AS uuid)) RETURNING *"),
                                     {"id": str(agency_id), "year": payload.year, "country": payload.country_code.upper() if payload.country_code else None,
                                      "outcome": payload.outcome, "verified": payload.verified}).mappings().first()
            if not row:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Agency not found."})
            _refresh_agency_trust(connection, agency_id)
            _audit(connection, admin.id, "agency_outcome_create", str(row["id"]), dict(row))
            return dict(row)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.post("/agencies/{agency_id}/scan", status_code=202)
def scan_agency_ads(agency_id: UUID, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            agency = connection.execute(text("SELECT ad_texts FROM agencies WHERE id=CAST(:id AS uuid)"), {"id": str(agency_id)}).mappings().first()
        if not agency:
            raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Agency not found."})
        content_hash = hashlib.sha256(json.dumps(agency["ad_texts"] or [], ensure_ascii=False).encode()).hexdigest()
        flags = get_cached_json("agency_ad_scan", content_hash)
        if flags is None:
            from app.ai.scan_ads import scan_ads

            flags = scan_ads(agency["ad_texts"])
            set_cached_json("agency_ad_scan", content_hash, flags)
        if not isinstance(flags, list):
            raise ValueError("The ad scanner must return a list of claims")
        saved = []
        with get_engine().begin() as connection:
            for flag in flags:
                if not isinstance(flag, dict) or not flag.get("evidence_url") or not flag.get("claim"):
                    continue
                row = connection.execute(text("INSERT INTO agency_signals (agency_id, signal, status, evidence_url, note, ai_flag, admin_confirmed) "
                                              "VALUES (CAST(:id AS uuid), 'no_misleading_ads', 'warning', :url, :note, true, false) RETURNING id"),
                                         {"id": str(agency_id), "url": flag["evidence_url"], "note": flag["claim"]}).scalar_one()
                saved.append(str(row))
            _audit(connection, admin.id, "agency_ad_scan", str(agency_id), {"flags_created": len(saved)})
        return {"status": "done", "signals_pending_review": saved}
    except HTTPException:
        raise
    except ModuleNotFoundError as exc:
        raise HTTPException(503, detail={"code": "AI_NOT_CONFIGURED", "message": "The ad scanner is not configured yet."}) from exc
    except (SQLAlchemyError, ValueError) as exc:
        raise _http_db(exc) from exc


@router.patch("/signals/{signal_id}/confirm")
def confirm_agency_signal(signal_id: UUID, payload: SignalConfirmation, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            row = connection.execute(text("SELECT agency_id, signal, status, evidence_url, note FROM agency_signals "
                                          "WHERE id=CAST(:id AS uuid) AND ai_flag=true AND admin_confirmed=false FOR UPDATE"),
                                     {"id": str(signal_id)}).mappings().first()
            if not row:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Pending signal not found."})
            if payload.confirmed:
                connection.execute(text("UPDATE agency_signals SET admin_confirmed=true, checked_at=now() WHERE id=CAST(:id AS uuid)"), {"id": str(signal_id)})
                _refresh_agency_trust(connection, row["agency_id"])
                status = "confirmed"
            else:
                connection.execute(text("DELETE FROM agency_signals WHERE id=CAST(:id AS uuid)"), {"id": str(signal_id)})
                _refresh_agency_trust(connection, row["agency_id"])
                status = "rejected"
            _audit(connection, admin.id, "agency_signal_confirmation", str(signal_id), {"decision": status, "evidence_url": row["evidence_url"]})
            return {"signal_id": str(signal_id), "status": status}
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/users")
def admin_users(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), _admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT u.id, u.full_name, u.email, u.role::text AS role, u.plan::text AS plan, "
                                           "u.created_at, sp.completeness, sp.confirmed_at, "
                                           "(SELECT count(*) FROM upgrade_requests ur WHERE ur.user_id=u.id AND ur.status='open') AS open_requests "
                                           "FROM users u LEFT JOIN student_profiles sp ON sp.user_id=u.id "
                                           "ORDER BY u.created_at DESC LIMIT :limit OFFSET :offset"),
                                      {"limit": limit, "offset": offset}).mappings().all()
            return {"items": [dict(row) for row in rows]}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.put("/users/{user_id}/plan")
def set_user_plan(user_id: UUID, payload: PlanUpdate, admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            old_plan = connection.execute(text("SELECT plan::text FROM users WHERE id=CAST(:id AS uuid) FOR UPDATE"), {"id": str(user_id)}).scalar_one_or_none()
            if old_plan is None:
                raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "User not found."})
            if old_plan != payload.plan:
                connection.execute(text("UPDATE users SET plan=CAST(:plan AS plan_type) WHERE id=CAST(:id AS uuid)"), {"id": str(user_id), "plan": payload.plan})
                connection.execute(text("INSERT INTO plan_changes (user_id, admin_id, from_plan, to_plan, reason) "
                                         "VALUES (CAST(:id AS uuid), CAST(:admin AS uuid), CAST(:old AS plan_type), CAST(:new AS plan_type), :reason)"),
                                    {"id": str(user_id), "admin": admin.id, "old": old_plan, "new": payload.plan, "reason": payload.reason})
                _audit(connection, admin.id, "plan_change", str(user_id), {"old": old_plan, "new": payload.plan, "reason": payload.reason})
            return {"id": str(user_id), "plan": payload.plan}
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/stats")
def admin_stats(_admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            users = connection.execute(text("SELECT count(*) AS signups, count(*) FILTER (WHERE plan='free') AS free, "
                                            "count(*) FILTER (WHERE plan='standard') AS standard, count(*) FILTER (WHERE plan='premium') AS premium "
                                            "FROM users")).mappings().one()
            profile = connection.execute(text("SELECT coalesce(avg(completeness),0) AS average_completeness, "
                                              "count(*) FILTER (WHERE confirmed_at IS NOT NULL) AS confirmed FROM student_profiles")).mappings().one()
            extraction = connection.execute(text("SELECT count(*) FILTER (WHERE status='done') AS done, count(*) AS total FROM cv_uploads")).mappings().one()
            freshness = connection.execute(text("SELECT count(*) FILTER (WHERE verified_at >= now() - interval '7 days') AS fresh, count(*) AS total FROM programs WHERE status='published'")).mappings().one()
            spend = connection.execute(text("SELECT coalesce(sum(cost_dzd),0) AS cost_dzd FROM ai_calls WHERE created_at >= CURRENT_DATE")).scalar_one()
            signups_week = connection.execute(
                text("SELECT count(*) FROM users WHERE created_at >= now() - interval '7 days'")
            ).scalar_one()
            ai_calls_today = connection.execute(
                text("SELECT count(*) FROM ai_calls WHERE created_at >= CURRENT_DATE")
            ).scalar_one()
            total_extraction = int(extraction["total"])
            extraction_success = round(100 * int(extraction["done"]) / total_extraction) if total_extraction else 0
            total_freshness = int(freshness["total"])
            freshness_pct = round(100 * int(freshness["fresh"]) / total_freshness) if total_freshness else 0
            budget = int(get_setting("AI_DAILY_BUDGET_DZD", "4000") or "4000")
            spend_dzd = float(spend)
            return {
                "users": dict(users),
                "profiles": dict(profile),
                "extraction": dict(extraction),
                "catalogue": dict(freshness),
                "signups": int(users["signups"]),
                "signups_week": int(signups_week),
                "completion_pct": round(float(profile["average_completeness"])),
                "extraction_success_pct": extraction_success,
                "freshness_pct": freshness_pct,
                "ai_spend_today_dzd": spend_dzd,
                "ai_cap_dzd": budget,
                "ai_calls_today": int(ai_calls_today),
                "cache_hit_pct": 0,
                "ai_credit_left_dzd": max(0, budget - int(spend_dzd)),
                "ai_daily_budget_dzd": budget,
            }
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/audit")
def audit_logs(limit: int = Query(100, ge=1, le=500), before: datetime | None = None, _admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(text("SELECT id, actor_id, action, target, meta, at FROM audit_logs "
                                           "WHERE (:before IS NULL OR at < :before) ORDER BY at DESC LIMIT :limit"),
                                      {"before": before, "limit": limit}).mappings().all()
            return {"items": [dict(row) for row in rows]}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc


@router.get("/jobs")
def admin_jobs(limit: int = Query(100, ge=1, le=500), _admin: CurrentUser = ADMIN) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            imports = [dict(row) for row in connection.execute(text("SELECT id, file_name, status::text AS status, rows_found, error, created_at "
                                                                    "FROM program_imports ORDER BY created_at DESC LIMIT :limit"), {"limit": limit}).mappings()]
            research = [dict(row) for row in connection.execute(text("SELECT id, country_code, city, trigger, status::text AS status, error, started_at, finished_at "
                                                                     "FROM cost_research_jobs ORDER BY started_at DESC NULLS LAST LIMIT :limit"), {"limit": limit}).mappings()]
            notifications = [dict(row) for row in connection.execute(text("SELECT id, application_id, days_before, status::text AS status, attempts, error, send_on "
                                                                           "FROM notifications ORDER BY send_on DESC LIMIT :limit"), {"limit": limit}).mappings()]
            uploads = [dict(row) for row in connection.execute(text("SELECT id, doc_kind, status::text AS status, error, created_at "
                                                                     "FROM cv_uploads ORDER BY created_at DESC LIMIT :limit"), {"limit": limit}).mappings()]
            items = []
            items.extend({
                "id": str(row["id"]),
                "label": f"Import · {row.get('file_name') or 'Programme'}",
                "detail": f"{row.get('rows_found') or 0} lignes",
                "status": row["status"],
            } for row in imports)
            items.extend({
                "id": str(row["id"]),
                "label": f"Recherche · {row.get('city') or row.get('country_code')}",
                "detail": row.get("trigger") or "Manuelle",
                "status": row["status"],
            } for row in research)
            items.extend({
                "id": str(row["id"]),
                "label": f"Notification J-{row.get('days_before')}",
                "detail": str(row.get("send_on") or ""),
                "status": row["status"],
            } for row in notifications)
            items.extend({
                "id": str(row["id"]),
                "label": f"CV · {row.get('doc_kind') or 'document'}",
                "detail": row.get("error") or "",
                "status": row["status"],
            } for row in uploads)
            return {"items": items, "imports": imports, "cost_research": research, "notifications": notifications, "cv_uploads": uploads}
    except SQLAlchemyError as exc:
        raise _http_db(exc) from exc
