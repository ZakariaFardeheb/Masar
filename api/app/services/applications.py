"""Followed-programme lifecycle, dashboard readiness, and daily notifications."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import DatabaseUnavailable, get_engine
from app.services.costs import (
    ExchangeRateUnavailable,
    calculate_total_eur,
    get_current_fx,
    load_cost_items,
    select_cost_items,
)
from app.services.email import EmailDeliveryError, send_email
from app.services.fx import FXRefreshError, refresh_exchange_rate
from app.services.profile import ProfileNotFound, get_profile


ALGIERS = ZoneInfo("Africa/Algiers")
APP_STATUSES = {"in_preparation", "submitted", "under_review", "accepted", "rejected", "enrolled"}


class ApplicationNotFound(LookupError):
    """The requested programme/application is not available to the student."""


class InvalidApplicationUpdate(ValueError):
    """No valid application fields were supplied."""


def list_applications(user_id: str) -> list[dict[str, Any]]:
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(
                text(
                    "SELECT a.id, a.program_id, a.status::text AS status, a.muted, a.submitted_at, "
                    "a.decision_at, p.title, p.deadline, p.level, i.name AS institution, "
                    "i.city, i.country_code FROM applications a "
                    "JOIN programs p ON p.id = a.program_id JOIN institutions i ON i.id = p.institution_id "
                    "WHERE a.user_id = CAST(:user_id AS uuid) ORDER BY p.deadline NULLS LAST, p.title"
                ),
                {"user_id": user_id},
            ).mappings()
            return [dict(row) for row in rows]
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not list applications") from exc


def follow_programme(user_id: str, program_id: UUID) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            row = connection.execute(
                text(
                    "INSERT INTO applications (user_id, program_id) "
                    "SELECT CAST(:user_id AS uuid), p.id FROM programs p "
                    "WHERE p.id = CAST(:program_id AS uuid) AND p.status = 'published' "
                    "ON CONFLICT (user_id, program_id) DO NOTHING "
                    "RETURNING id, program_id, status::text AS status, muted"
                ),
                {"user_id": user_id, "program_id": str(program_id)},
            ).mappings().first()
            if not row:
                row = connection.execute(
                    text(
                        "SELECT a.id, a.program_id, a.status::text AS status, a.muted "
                        "FROM applications a JOIN programs p ON p.id = a.program_id "
                        "WHERE a.user_id = CAST(:user_id AS uuid) AND p.id = CAST(:program_id AS uuid) "
                        "AND p.status = 'published'"
                    ),
                    {"user_id": user_id, "program_id": str(program_id)},
                ).mappings().first()
            if not row:
                raise ApplicationNotFound
            return dict(row)
    except ApplicationNotFound:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not follow the programme") from exc


def update_application(user_id: str, application_id: UUID, updates: dict[str, Any]) -> dict[str, Any]:
    if not updates or set(updates) - {"status", "muted"}:
        raise InvalidApplicationUpdate
    if "status" in updates and updates["status"] not in APP_STATUSES:
        raise InvalidApplicationUpdate
    assignments = []
    params: dict[str, Any] = {"id": str(application_id), "user_id": user_id}
    if "status" in updates:
        assignments.append("status = CAST(:status AS app_status)")
        params["status"] = updates["status"]
        assignments.append(
            "submitted_at = CASE WHEN :status = 'submitted' THEN COALESCE(submitted_at, now()) "
            "WHEN :status = 'in_preparation' THEN NULL ELSE submitted_at END"
        )
        assignments.append(
            "decision_at = CASE WHEN :status IN ('accepted', 'rejected') THEN COALESCE(decision_at, now()) "
            "WHEN :status NOT IN ('accepted', 'rejected') THEN NULL ELSE decision_at END"
        )
    if "muted" in updates:
        assignments.append("muted = :muted")
        params["muted"] = updates["muted"]
    try:
        with get_engine().begin() as connection:
            row = connection.execute(
                text(
                    "UPDATE applications SET " + ", ".join(assignments) + " "
                    "WHERE id = CAST(:id AS uuid) AND user_id = CAST(:user_id AS uuid) "
                    "RETURNING id, program_id, status::text AS status, muted, submitted_at, decision_at"
                ),
                params,
            ).mappings().first()
            if not row:
                raise ApplicationNotFound
            if updates.get("muted") is True:
                connection.execute(
                    text("UPDATE notifications SET status = 'cancelled' WHERE application_id = CAST(:id AS uuid) AND status IN ('scheduled', 'failed')"),
                    {"id": str(application_id)},
                )
            return dict(row)
    except ApplicationNotFound:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not update the application") from exc


def _agency_suggestion(connection: Any, user_id: str, applications: list[dict[str, Any]]) -> bool:
    if not applications:
        return False
    try:
        profile = connection.execute(
            text("SELECT budget_dzd FROM student_profiles WHERE user_id = CAST(:id AS uuid)"),
            {"id": user_id},
        ).mappings().first()
        if not profile or profile["budget_dzd"] is None:
            return False
        margin_row = connection.execute(
            text("SELECT value FROM matching_config WHERE key = 'agency_margin'")
        ).scalar_one_or_none()
        if margin_row is None:
            return False
        fx = get_current_fx(connection)
        rows = load_cost_items(connection, applications, "standard")
        margin = Decimal(str(margin_row))
        budget_eur = Decimal(profile["budget_dzd"]) / Decimal(str(fx["rate_dzd"]))
        for program in applications:
            selected = select_cost_items(program, rows, "standard")
            total_eur, missing = calculate_total_eur(program, selected)
            if not missing and budget_eur >= total_eur * (Decimal(1) + margin):
                return True
    except (DatabaseUnavailable, ExchangeRateUnavailable, ValueError, TypeError):
        return False
    return False


def get_dashboard(user_id: str, language: str = "fr") -> dict[str, Any]:
    try:
        profile = get_profile(user_id)
    except ProfileNotFound:
        profile = {"missing": ["profile"], "completeness": 0}
    except DatabaseUnavailable:
        raise
    try:
        with get_engine().connect() as connection:
            user_language = connection.execute(
                text("SELECT ui_language FROM users WHERE id = CAST(:id AS uuid)"), {"id": user_id}
            ).scalar_one_or_none()
            lang = "ar" if language == "ar" or user_language == "ar" else "fr"
            today = datetime.now(ALGIERS).date()
            rows = connection.execute(
                text(
                    "SELECT a.id AS application_id, a.program_id, a.status::text AS status, a.muted, "
                    "p.title AS program, p.deadline, p.level, i.name AS institution, "
                    "i.country_code, i.city, p.tuition_eur, p.application_fee_eur "
                    "FROM applications a JOIN programs p ON p.id = a.program_id "
                    "JOIN institutions i ON i.id = p.institution_id "
                    "WHERE a.user_id = CAST(:id AS uuid) AND p.status = 'published' "
                    "ORDER BY p.deadline NULLS LAST, p.title"
                ),
                {"id": user_id},
            ).mappings().all()
            applications = [dict(row) for row in rows]
            deadlines = [
                {
                    "application_id": str(row["application_id"]),
                    "program_id": str(row["program_id"]),
                    "institution": row["institution"],
                    "program": row["program"],
                    "deadline": row["deadline"],
                    "days_left": (row["deadline"] - today).days if row["deadline"] else None,
                    "muted": row["muted"],
                    "status": row["status"],
                    "file_ready": 0,
                }
                for row in applications if row["deadline"] is not None
            ]
            requirement_count = 0
            accepted_count = 0
            next_missing: dict[str, Any] | None = None
            app_readiness: dict[str, tuple[int, int]] = {}
            for app in applications:
                app_required = app_accepted = 0
                requirements = connection.execute(
                    text(
                        "SELECT r.doc_type, r.translation_needed FROM doc_requirements r "
                        "JOIN countries c ON c.code = :country_code "
                        "WHERE r.country_code = c.code AND r.procedure IS NOT DISTINCT FROM c.procedure "
                        "AND r.level = :level ORDER BY r.doc_type"
                    ),
                    {"country_code": app["country_code"], "level": app["level"]},
                ).mappings().all()
                for requirement in requirements:
                    requirement_count += 1
                    app_required += 1
                    accepted = connection.execute(
                        text(
                            "SELECT 1 FROM documents d WHERE d.user_id = CAST(:user_id AS uuid) "
                            "AND d.doc_type = :doc_type AND d.status = 'accepted' "
                            "AND (d.program_id IS NULL OR d.program_id = CAST(:program_id AS uuid)) LIMIT 1"
                        ),
                        {"user_id": user_id, "doc_type": requirement["doc_type"], "program_id": str(app["program_id"])},
                    ).first()
                    if accepted:
                        accepted_count += 1
                        app_accepted += 1
                    elif next_missing is None:
                        next_missing = {"doc_type": requirement["doc_type"], "program_id": str(app["program_id"])}
                app_readiness[str(app["application_id"])] = (app_accepted, app_required)
            for deadline in deadlines:
                accepted, required = app_readiness.get(deadline["application_id"], (0, 0))
                deadline["file_ready"] = round(accepted / required * 100) if required else 0
            profile_score = int(profile.get("completeness", 0))
            readiness = profile_score if not requirement_count else round(profile_score * 0.6 + accepted_count / requirement_count * 40)
            if profile.get("missing"):
                field = profile["missing"][0]
                labels = {
                    "bac_year": ("Ajoutez votre année du bac", "أضف سنة البكالوريا"),
                    "bac_stream": ("Ajoutez votre filière du bac", "أضف شعبة البكالوريا"),
                    "bac_avg": ("Ajoutez votre moyenne du bac", "أضف معدل البكالوريا"),
                    "major": ("Ajoutez votre spécialité", "أضف تخصصك"),
                    "level": ("Ajoutez votre niveau d’études", "أضف مستواك الدراسي"),
                    "budget_dzd": ("Ajoutez votre budget", "أضف ميزانيتك"),
                    "target_countries": ("Choisissez un pays", "اختر بلدًا للدراسة"),
                    "target_level": ("Choisissez un niveau cible", "اختر المستوى الدراسي المطلوب"),
                    "language": ("Ajoutez un niveau de langue", "أضف مستواك اللغوي"),
                    "profile": ("Complétez votre profil", "أكمل ملفك الشخصي"),
                }
                next_step = {"code": "COMPLETE_PROFILE", "label": labels.get(field, labels["profile"])[0 if lang == "fr" else 1], "detail": "Complétez les informations manquantes" if lang == "fr" else "أكمل المعلومات الناقصة", "link": "/profile"}
            elif not profile.get("confirmed", False):
                next_step = {
                    "code": "CONFIRM_PROFILE",
                    "label": "Confirmez votre profil" if lang == "fr" else "أكد معلومات ملفك الشخصي",
                    "detail": "Vérifiez les informations extraites de votre CV" if lang == "fr" else "تحقق من المعلومات المستخرجة من سيرتك الذاتية",
                    "link": "/profile",
                }
            elif next_missing:
                doc_labels = {
                    "passport": ("Téléversez votre passeport", "ارفع جواز سفرك"),
                    "transcript": ("Téléversez votre relevé de notes", "ارفع كشف نقاطك"),
                    "bac_certificate": ("Téléversez votre attestation de bac", "ارفع شهادة البكالوريا"),
                }
                next_step = {
                    "code": "UPLOAD_" + next_missing["doc_type"].upper(),
                    "label": doc_labels.get(next_missing["doc_type"], ("Ajoutez un document", "أضف وثيقة"))[0 if lang == "fr" else 1],
                    "detail": "Préparez les pièces demandées pour votre candidature" if lang == "fr" else "جهّز الوثائق المطلوبة لطلبك",
                    "link": f"/file/{next_missing['program_id']}",
                }
            elif not applications:
                next_step = {"code": "FOLLOW_PROGRAMME", "label": "Choisissez une formation" if lang == "fr" else "اختر برنامجًا دراسيًا", "detail": "Consultez les formations qui correspondent à votre profil" if lang == "fr" else "تصفح البرامج المناسبة لملفك", "link": "/programmes"}
            else:
                next_step = None
            agency_suggestion = _agency_suggestion(connection, user_id, applications)
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not prepare the dashboard") from exc
    return {
        "next_step": next_step,
        "readiness": max(0, min(100, readiness)),
        "deadlines": deadlines,
        "applications": [
            {
                "application_id": str(app["application_id"]),
                "program_id": str(app["program_id"]),
                "institution": app["institution"],
                "program": app["program"],
                "deadline": app["deadline"].isoformat() if app["deadline"] else None,
                "days_left": (app["deadline"] - today).days if app["deadline"] else None,
                "muted": app["muted"],
                "status": app["status"],
                "file_ready": round(
                    app_readiness[str(app["application_id"])][0]
                    / app_readiness[str(app["application_id"])][1] * 100
                ) if app_readiness.get(str(app["application_id"]), (0, 0))[1] else 0,
            }
            for app in applications
        ],
        "agency_suggestion": agency_suggestion,
    }


def _notification_body(language: str, title: str, deadline: date, days_before: int) -> tuple[str, str]:
    if language == "ar":
        subject = f"تذكير بموعد التقديم: {title}"
        body = f"تبقى {days_before} يومًا على موعد التقديم لبرنامج {title}. آخر أجل: {deadline.isoformat()}."
    else:
        subject = f"Rappel de candidature : {title}"
        body = f"Il reste {days_before} jours avant la date limite de {title}. Échéance : {deadline.isoformat()}."
    return subject, body


def run_daily_jobs() -> dict[str, Any]:
    today = datetime.now(ALGIERS).date()
    fx_result: dict[str, Any] = {"status": "not_run"}
    engine = get_engine()
    sent = failed = archived = scheduled = 0
    connection = engine.connect()
    locked = False
    try:
        locked = bool(connection.execute(text("SELECT pg_try_advisory_lock(734120261)")).scalar_one())
        if not locked:
            return {"fx": fx_result, "archived": 0, "notifications": {"scheduled": 0, "sent": 0, "failed": 0}, "status": "already_running"}
        connection.commit()
        try:
            fx_result = {"status": "ok", **refresh_exchange_rate()}
        except (FXRefreshError, DatabaseUnavailable) as exc:
            fx_result = {"status": "warning", "error": str(exc)}
            try:
                with get_engine().connect() as fx_connection:
                    previous = get_current_fx(fx_connection)
                    fx_result["last_good"] = previous["fetched_at"].isoformat()
            except Exception:
                fx_result["last_good"] = None
        with connection.begin():
            archived = connection.execute(
                text("UPDATE programs SET status = 'archived', updated_at = now() "
                     "WHERE status = 'published' AND deadline < :today"),
                {"today": today},
            ).rowcount or 0
            connection.execute(
                text("UPDATE notifications n SET status = 'cancelled' FROM applications a, programs p "
                     "WHERE n.application_id = a.id AND a.program_id = p.id AND n.status IN ('scheduled', 'failed') "
                     "AND (a.muted = true OR p.status <> 'published' OR p.deadline IS NULL)"),
            )
            followed = connection.execute(
                text("SELECT a.id AS application_id, a.user_id, p.deadline FROM applications a "
                     "JOIN programs p ON p.id = a.program_id WHERE a.muted = false "
                     "AND p.status = 'published' AND p.deadline IS NOT NULL AND p.deadline >= :today"),
                {"today": today},
            ).mappings().all()
            for application in followed:
                for days_before in (14, 7, 2):
                    send_on = application["deadline"] - timedelta(days=days_before)
                    result = connection.execute(
                        text("INSERT INTO notifications (user_id, application_id, days_before, send_on) "
                             "VALUES (CAST(:user_id AS uuid), CAST(:application_id AS uuid), :days_before, :send_on) "
                             "ON CONFLICT (application_id, days_before) DO UPDATE SET "
                             "send_on = EXCLUDED.send_on, "
                             "status = CASE WHEN notifications.status = 'sent' THEN 'sent'::notif_status "
                             "WHEN notifications.attempts >= 3 THEN 'failed'::notif_status ELSE 'scheduled'::notif_status END, "
                             "attempts = CASE WHEN notifications.send_on IS DISTINCT FROM EXCLUDED.send_on THEN 0 ELSE notifications.attempts END, "
                             "error = CASE WHEN notifications.send_on IS DISTINCT FROM EXCLUDED.send_on THEN NULL ELSE notifications.error END "
                             "WHERE notifications.status <> 'sent'"),
                        {"user_id": str(application["user_id"]), "application_id": str(application["application_id"]),
                         "days_before": days_before, "send_on": send_on},
                    )
                    scheduled += max(result.rowcount or 0, 0)
        due = connection.execute(
            text("SELECT n.id, n.application_id, n.days_before, n.attempts, u.email, u.ui_language, "
                 "p.title, p.deadline FROM notifications n JOIN applications a ON a.id = n.application_id "
                 "JOIN users u ON u.id = n.user_id JOIN programs p ON p.id = a.program_id "
                 "WHERE n.status IN ('scheduled', 'failed') AND n.attempts < 3 AND n.send_on <= :today "
                 "AND a.muted = false AND p.status = 'published' AND p.deadline >= :today "
                 "ORDER BY n.send_on, n.id FOR UPDATE OF n SKIP LOCKED"),
            {"today": today},
        ).mappings().all()
        for item in due:
            subject, body = _notification_body(item["ui_language"], item["title"], item["deadline"], item["days_before"])
            next_attempt = item["attempts"] + 1
            try:
                send_email(to=item["email"], subject=subject, text_body=body, idempotency_key=str(item["id"]))
                connection.execute(
                    text("UPDATE notifications SET status = 'sent', attempts = :attempts, sent_at = now(), error = NULL "
                         "WHERE id = CAST(:id AS uuid)"),
                    {"id": str(item["id"]), "attempts": next_attempt},
                )
                sent += 1
            except EmailDeliveryError:
                connection.execute(
                    text("UPDATE notifications SET status = 'failed', attempts = :attempts, error = 'EMAIL_DELIVERY_FAILED' "
                         "WHERE id = CAST(:id AS uuid)"),
                    {"id": str(item["id"]), "attempts": next_attempt},
                )
                failed += 1
        connection.commit()
        return {
            "fx": fx_result,
            "archived": archived,
            "notifications": {"scheduled": scheduled, "sent": sent, "failed": failed},
        }
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Daily jobs could not be completed") from exc
    finally:
        if locked:
            try:
                connection.execute(text("SELECT pg_advisory_unlock(734120261)"))
            except SQLAlchemyError:
                pass
        connection.close()
