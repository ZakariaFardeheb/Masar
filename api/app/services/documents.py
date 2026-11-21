"""Document checklist, upload records, fair use, and rule-based checks."""

from __future__ import annotations

import calendar
import json
import re
import unicodedata
from datetime import date, datetime
from difflib import SequenceMatcher
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import DatabaseUnavailable, get_engine


class DocumentNotFound(LookupError):
    """A requested programme or owned document does not exist."""


class DocumentFairUseLimit(RuntimeError):
    """The user's daily document-check allowance has been used."""


class FairUseConfigurationUnavailable(RuntimeError):
    """The document fair-use limit is missing from matching_config."""


class DocumentProgramInvalid(ValueError):
    """The provided programme is not available for the student's application."""


def _normalize_name(value: Any) -> str:
    normalized = unicodedata.normalize("NFKD", str(value or "")).casefold()
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return "".join(char for char in normalized if char.isalnum())


def _names_match(left: Any, right: Any) -> bool:
    a, b = _normalize_name(left), _normalize_name(right)
    if not a or not b:
        return True
    if a == b:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.88


def _date_value(value: Any):
    if not value:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _issue(code: str, values: dict[str, Any], language: str) -> dict[str, str]:
    messages = {
        "NAME_MISMATCH": {
            "fr": ("Le nom du document ne correspond pas aux informations du compte.", "Demandez une correction ou une attestation de concordance."),
            "ar": ("الاسم في الوثيقة لا يطابق معلومات الحساب.", "اطلب تصحيح الوثيقة أو شهادة تطابق الأسماء."),
        },
        "BIRTH_DATE_MISMATCH": {
            "fr": ("La date de naissance du document ne correspond pas au compte.", "Vérifiez la date et demandez une correction si nécessaire."),
            "ar": ("تاريخ الميلاد في الوثيقة لا يطابق الحساب.", "تحقق من التاريخ واطلب تصحيحه عند الحاجة."),
        },
        "PASSPORT_EXPIRY": {
            "fr": ("Le passeport expire avant la date requise (échéance + 6 mois).", "Renouvelez le passeport avant de déposer le dossier."),
            "ar": ("تنتهي صلاحية جواز السفر قبل المدة المطلوبة (الموعد النهائي + 6 أشهر).", "جدّد جواز السفر قبل إيداع الملف."),
        },
        "EXTRACTION_INCOMPLETE": {
            "fr": ("Les informations essentielles n’ont pas pu être lues.", "Téléversez une copie nette ou vérifiez le document manuellement."),
            "ar": ("تعذرت قراءة المعلومات الأساسية.", "ارفع نسخة واضحة أو تحقق من الوثيقة يدويًا."),
        },
        "CHECK_NOT_CONFIGURED": {
            "fr": ("La vérification automatique n’est pas encore configurée.", "Réessayez plus tard ou vérifiez le document manuellement."),
            "ar": ("التحقق الآلي غير مهيأ بعد.", "أعد المحاولة لاحقًا أو تحقق من الوثيقة يدويًا."),
        },
        "DOCUMENT_CHECK_FAILED": {
            "fr": ("La vérification du document a échoué.", "Réessayez avec une copie nette ou vérifiez-la manuellement."),
            "ar": ("تعذر التحقق من الوثيقة.", "أعد المحاولة بنسخة واضحة أو تحقق منها يدويًا."),
        },
        "QUEUE_UNAVAILABLE": {
            "fr": ("La vérification n’a pas pu démarrer.", "Réessayez de téléverser le document."),
            "ar": ("تعذر بدء التحقق.", "أعد رفع الوثيقة."),
        },
    }
    lang = "ar" if language == "ar" else "fr"
    message, fix = messages[code][lang]
    return {"code": code, "message": message, "fix": fix}


def normalize_extraction(payload: dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload.get("fields"), list):
        result = {
            item.get("field"): item.get("value")
            for item in payload["fields"]
            if isinstance(item, dict) and isinstance(item.get("field"), str)
        }
        return result
    return payload


def evaluate_document(
    extracted: dict[str, Any],
    *,
    profile_name: str | None,
    profile_birth_date: Any,
    other_names: list[str],
    deadline: Any,
    doc_type: str,
    language: str = "fr",
) -> tuple[list[dict[str, str]], Any]:
    fields = normalize_extraction(extracted)
    issues: list[dict[str, str]] = []
    name = fields.get("name") or fields.get("full_name")
    if not name and doc_type in {"passport", "transcript", "bac_certificate"}:
        issues.append(_issue("EXTRACTION_INCOMPLETE", {}, language))
    elif name:
        references = [*other_names, *([profile_name] if profile_name else [])]
        if references and not any(_names_match(name, reference) for reference in references):
            issues.append(_issue("NAME_MISMATCH", {}, language))

    extracted_birth = _date_value(fields.get("date_of_birth"))
    expected_birth = _date_value(profile_birth_date)
    if extracted_birth and expected_birth and extracted_birth != expected_birth:
        issues.append(_issue("BIRTH_DATE_MISMATCH", {}, language))

    expiry = _date_value(fields.get("expires_at") or fields.get("expiry_date"))
    programme_deadline = _date_value(deadline)
    if doc_type == "passport" and programme_deadline and not expiry:
        if not any(item["code"] == "EXTRACTION_INCOMPLETE" for item in issues):
            issues.append(_issue("EXTRACTION_INCOMPLETE", {}, language))
    if doc_type == "passport" and expiry and programme_deadline:
        month = programme_deadline.month + 6
        year = programme_deadline.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        expiry_day = min(programme_deadline.day, calendar.monthrange(year, month)[1])
        if expiry < date(year, month, expiry_day):
            issues.append(_issue("PASSPORT_EXPIRY", {}, language))
    return issues, expiry


def get_checklist(user_id: str, program_id: UUID, language: str) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            program = connection.execute(
                text(
                    "SELECT p.id, p.title, p.level, p.deadline, i.country_code, c.procedure "
                    "FROM programs p JOIN institutions i ON i.id = p.institution_id "
                    "JOIN countries c ON c.code = i.country_code "
                    "WHERE p.id = CAST(:program_id AS uuid) AND p.status IN ('published', 'archived')"
                ),
                {"program_id": str(program_id)},
            ).mappings().first()
            if not program:
                raise DocumentNotFound
            requirements = connection.execute(
                text(
                    "SELECT doc_type, translation_needed, notes FROM doc_requirements "
                    "WHERE country_code = :country_code AND procedure IS NOT DISTINCT FROM :procedure AND level = :level "
                    "ORDER BY doc_type"
                ),
                {"country_code": program["country_code"], "procedure": program["procedure"], "level": program["level"]},
            ).mappings().all()
            documents = connection.execute(
                text(
                    "SELECT id, doc_type, status::text AS status, extracted, issues "
                    "FROM documents WHERE user_id = CAST(:user_id AS uuid) "
                    "AND (program_id IS NULL OR program_id = CAST(:program_id AS uuid)) "
                    "ORDER BY created_at DESC"
                ),
                {"user_id": user_id, "program_id": str(program_id)},
            ).mappings().all()
    except DocumentNotFound:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not load the document checklist") from exc

    latest_by_type: dict[str, dict[str, Any]] = {}
    for row in documents:
        if row["doc_type"] not in latest_by_type:
            latest_by_type[row["doc_type"]] = dict(row)
    labels = {
        "passport": ("Passeport", "جواز السفر"),
        "transcript": ("Relevé de notes", "كشف النقاط"),
        "bac_certificate": ("Attestation du bac", "شهادة البكالوريا"),
    }
    items = []
    for requirement in requirements:
        document = latest_by_type.get(requirement["doc_type"])
        status = "missing" if not document else document["status"]
        if status == "uploaded":
            status = "checking"
        issues = document["issues"] or [] if document else []
        items.append(
            {
                "doc_type": requirement["doc_type"],
                "label": labels.get(requirement["doc_type"], (requirement["doc_type"], requirement["doc_type"]))[language == "ar"],
                "detail": requirement["notes"] or (
                    ("الترجمة مطلوبة" if requirement["translation_needed"] else "وثيقة مطلوبة")
                    if language == "ar" else
                    ("Traduction requise" if requirement["translation_needed"] else "Document requis")
                ),
                "required": True,
                "translation_needed": requirement["translation_needed"],
                "notes": requirement["notes"],
                "status": status,
                "document_id": str(document["id"]) if document else None,
                "issues": issues,
            }
        )
    accepted = sum(item["status"] == "accepted" for item in items)
    today = date.today()
    days_left = (program["deadline"] - today).days if program["deadline"] else None
    return {
        "program_id": str(program_id), "program": program["title"],
        "procedure": program["procedure"] or "standard", "deadline": program["deadline"],
        "days_left": days_left, "readiness": round(accepted / len(items) * 100) if items else 0,
        "accepted": accepted, "total": len(items), "items": items,
        "vault": [{"name": item["doc_type"], "private": True} for item in items if item["document_id"]],
    }


def create_document(
    document_id: UUID,
    user_id: str,
    doc_type: str,
    file_path: str,
    file_hash: str,
    program_id: UUID | None,
) -> None:
    try:
        with get_engine().begin() as connection:
            user = connection.execute(
                text("SELECT id FROM users WHERE id = CAST(:user_id AS uuid) FOR UPDATE"),
                {"user_id": user_id},
            ).first()
            if not user:
                raise DocumentNotFound
            fair_use = connection.execute(
                text("SELECT value FROM matching_config WHERE key = 'fair_use'")
            ).scalar_one_or_none()
            if not isinstance(fair_use, dict) or not isinstance(fair_use.get("docs_per_day"), int):
                raise FairUseConfigurationUnavailable
            used = connection.execute(
                text(
                    "SELECT count(*) FROM audit_logs WHERE actor_id = CAST(:user_id AS uuid) "
                    "AND action = 'document_check' AND at >= CURRENT_DATE"
                ),
                {"user_id": user_id},
            ).scalar_one()
            if used >= fair_use["docs_per_day"]:
                raise DocumentFairUseLimit
            if program_id is not None:
                enrolled = connection.execute(
                    text(
                        "SELECT 1 FROM applications a JOIN programs p ON p.id = a.program_id "
                        "WHERE a.user_id = CAST(:user_id AS uuid) "
                        "AND p.id = CAST(:program_id AS uuid) AND p.status = 'published'"
                    ),
                    {"user_id": user_id, "program_id": str(program_id)},
                ).first()
                if not enrolled:
                    raise DocumentProgramInvalid
            connection.execute(
                text(
                    "INSERT INTO documents (id, user_id, program_id, doc_type, file_path, file_hash, status) "
                    "VALUES (CAST(:id AS uuid), CAST(:user_id AS uuid), CAST(:program_id AS uuid), "
                    ":doc_type, :file_path, :file_hash, 'checking')"
                ),
                {"id": str(document_id), "user_id": user_id, "program_id": str(program_id) if program_id else None,
                 "doc_type": doc_type, "file_path": file_path, "file_hash": file_hash},
            )
            connection.execute(
                text(
                    "INSERT INTO audit_logs (actor_id, action, target, meta) "
                    "VALUES (CAST(:user_id AS uuid), 'document_check', :target, CAST(:meta AS jsonb))"
                ),
                {"user_id": user_id, "target": str(document_id), "meta": json.dumps({"doc_type": doc_type})},
            )
    except (DocumentNotFound, DocumentProgramInvalid, DocumentFairUseLimit, FairUseConfigurationUnavailable):
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not save the document upload") from exc


def fail_document(document_id: UUID, code: str, language: str = "fr") -> None:
    issue = _issue(code, {}, language)
    try:
        with get_engine().begin() as connection:
            connection.execute(
                text("UPDATE documents SET status = 'issue', issues = CAST(:issues AS jsonb) WHERE id = CAST(:id AS uuid)"),
                {"id": str(document_id), "issues": json.dumps([issue], ensure_ascii=False)},
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not record document check failure") from exc


def process_document_result(document_id: UUID, extracted: dict[str, Any]) -> None:
    try:
        with get_engine().begin() as connection:
            doc = connection.execute(
                text(
                    "SELECT d.user_id, d.doc_type, d.program_id, u.full_name, u.date_of_birth, u.ui_language, "
                    "p.deadline FROM documents d JOIN users u ON u.id = d.user_id "
                    "LEFT JOIN programs p ON p.id = d.program_id WHERE d.id = CAST(:id AS uuid) FOR UPDATE OF d"
                ),
                {"id": str(document_id)},
            ).mappings().first()
            if not doc:
                raise DocumentNotFound
            fields = normalize_extraction(extracted)
            existing_names = connection.execute(
                text(
                    "SELECT extracted FROM documents WHERE user_id = CAST(:user_id AS uuid) "
                    "AND id <> CAST(:id AS uuid) AND extracted IS NOT NULL"
                ),
                {"user_id": str(doc["user_id"]), "id": str(document_id)},
            ).scalars().all()
            names = []
            for item in existing_names:
                existing = normalize_extraction(item if isinstance(item, dict) else {})
                name = existing.get("name") or existing.get("full_name")
                if name:
                    names.append(name)
            issues, expiry = evaluate_document(
                fields, profile_name=doc["full_name"], profile_birth_date=doc["date_of_birth"],
                other_names=names, deadline=doc["deadline"], doc_type=doc["doc_type"], language=doc["ui_language"],
            )
            connection.execute(
                text(
                    "UPDATE documents SET status = :status, extracted = CAST(:extracted AS jsonb), "
                    "issues = CAST(:issues AS jsonb), expires_at = :expires_at WHERE id = CAST(:id AS uuid)"
                ),
                {"id": str(document_id), "status": "issue" if issues else "accepted",
                 "extracted": json.dumps(fields, ensure_ascii=False), "issues": json.dumps(issues, ensure_ascii=False),
                 "expires_at": expiry},
            )
    except DocumentNotFound:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not save document check results") from exc


def get_document(user_id: str, document_id: UUID) -> dict[str, Any] | None:
    try:
        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    "SELECT id, doc_type, file_path, status::text AS status, extracted, issues, expires_at, created_at "
                    "FROM documents WHERE id = CAST(:id AS uuid) AND user_id = CAST(:user_id AS uuid)"
                ),
                {"id": str(document_id), "user_id": user_id},
            ).mappings().first()
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read document status") from exc
    return dict(row) if row else None


def record_document_read(user_id: str, document_id: UUID) -> None:
    try:
        with get_engine().begin() as connection:
            connection.execute(
                text("INSERT INTO audit_logs (actor_id, action, target, meta) "
                     "VALUES (CAST(:user_id AS uuid), 'document_read', :target, '{}'::jsonb)"),
                {"user_id": user_id, "target": str(document_id)},
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not audit document access") from exc
