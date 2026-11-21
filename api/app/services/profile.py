"""Account and student-profile persistence, completeness, and deletion rules."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from supabase import ClientOptions, create_client

from app.config import get_setting
from app.db import DatabaseUnavailable, get_engine


PROFILE_DEFAULTS: dict[str, Any] = {
    "certificates": [],
    "bac_year": None,
    "bac_stream": None,
    "bac_avg": None,
    "level": None,
    "major": None,
    "institution": None,
    "yearly_avgs": [],
    "lang_fr": None,
    "lang_en": None,
    "lang_de": None,
    "lang_tr": None,
    "budget_dzd": None,
    "has_guarantor": None,
    "target_countries": [],
    "target_fields": [],
    "study_languages": [],
    "target_level": None,
    "completeness": 0,
    "confirmed_at": None,
    "updated_at": None,
}

PROFILE_FIELDS = tuple(PROFILE_DEFAULTS)
PROFILE_VALUE_FIELDS = tuple(
    field for field in PROFILE_FIELDS if field not in {"completeness", "confirmed_at", "updated_at"}
)
UPDATE_FIELDS = frozenset(PROFILE_VALUE_FIELDS)
LEVELS_REQUIRING_MAJOR = {"L1", "L2", "L3", "M1", "M2"}
REQUIRED_FIELDS = (
    "bac_stream",
    "bac_avg",
    "level",
    "budget_dzd",
    "target_countries",
    "target_level",
)


class ProfileNotFound(RuntimeError):
    """The authenticated user has not completed account setup."""


class ProfileIncomplete(RuntimeError):
    def __init__(self, missing: list[str]) -> None:
        super().__init__("Required profile fields are not confirmed")
        self.missing = missing


class ProfileConflict(RuntimeError):
    """A profile update conflicts with existing account data."""


class ExternalAccountServiceUnavailable(RuntimeError):
    """Supabase Storage or Auth could not complete a privacy operation."""


def _profile_row(connection: Connection, user_id: str) -> dict[str, Any]:
    row = connection.execute(
        text("SELECT * FROM student_profiles WHERE user_id = CAST(:user_id AS uuid)"),
        {"user_id": user_id},
    ).mappings().first()
    values = dict(PROFILE_DEFAULTS)
    if row:
        values.update(dict(row))
    return values


def _field_meta(connection: Connection, user_id: str) -> dict[str, dict[str, Any]]:
    rows = connection.execute(
        text(
            "SELECT field, source, confidence, excerpt, status "
            "FROM profile_field_meta WHERE user_id = CAST(:user_id AS uuid)"
        ),
        {"user_id": user_id},
    ).mappings()
    return {row["field"]: dict(row) for row in rows}


def _has_value(field: str, value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict, set)):
        return bool(value)
    return True


def _confirmed(field: str, profile: dict[str, Any], metadata: dict[str, dict[str, Any]]) -> bool:
    return _has_value(field, profile.get(field)) and metadata.get(field, {}).get("status") == "confirmed"


def _required_fields(profile: dict[str, Any]) -> list[str]:
    fields = list(REQUIRED_FIELDS)
    if profile.get("level") in LEVELS_REQUIRING_MAJOR:
        fields.insert(4, "major")
    return fields


def _missing_and_completeness(
    profile: dict[str, Any], metadata: dict[str, dict[str, Any]]
) -> tuple[list[str], int]:
    required = _required_fields(profile)
    missing = [field for field in required if not _confirmed(field, profile, metadata)]

    has_confirmed_language = any(
        _confirmed(field, profile, metadata) for field in ("lang_fr", "lang_en", "lang_de", "lang_tr")
    )
    if not has_confirmed_language:
        missing.insert(5 if "major" in required else 4, "language")

    total = len(required) + 1
    complete = total - len(missing)
    return missing, round(complete * 100 / total)


def _profile_bundle(connection: Connection, user_id: str) -> dict[str, Any]:
    profile = _profile_row(connection, user_id)
    metadata = _field_meta(connection, user_id)
    missing, completeness = _missing_and_completeness(profile, metadata)
    profile["completeness"] = completeness
    return {
        "profile": profile,
        "fields": [
            {
                "field": field,
                "value": profile.get(field),
                "status": metadata.get(field, {}).get(
                    "status", "missing" if not _has_value(field, profile.get(field)) else "to_confirm"
                ),
                "source": metadata.get(field, {}).get("source"),
                "confidence": metadata.get(field, {}).get("confidence"),
                "excerpt": metadata.get(field, {}).get("excerpt"),
            }
            for field in PROFILE_VALUE_FIELDS
        ],
        "completeness": completeness,
        "missing": missing,
        "confirmed": profile.get("confirmed_at") is not None,
    }


def create_or_update_account(
    user_id: str,
    email: str,
    *,
    full_name: str,
    date_of_birth: date,
    wilaya: str,
    commune: str,
    consents: set[str],
) -> tuple[dict[str, Any], bool]:
    """Upsert verified user basics, default profile, and explicit consent records."""
    try:
        with get_engine().begin() as connection:
            existing = connection.execute(
                text("SELECT id FROM users WHERE id = CAST(:user_id AS uuid) FOR UPDATE"),
                {"user_id": user_id},
            ).first()
            created = existing is None

            connection.execute(
                text(
                    "INSERT INTO users (id, full_name, email, date_of_birth, wilaya, commune) "
                    "VALUES (CAST(:user_id AS uuid), :full_name, :email, :date_of_birth, :wilaya, :commune) "
                    "ON CONFLICT (id) DO UPDATE SET full_name = EXCLUDED.full_name, email = EXCLUDED.email, "
                    "date_of_birth = EXCLUDED.date_of_birth, wilaya = EXCLUDED.wilaya, commune = EXCLUDED.commune"
                ),
                {
                    "user_id": user_id,
                    "full_name": full_name,
                    "email": email,
                    "date_of_birth": date_of_birth,
                    "wilaya": wilaya,
                    "commune": commune,
                },
            )
            connection.execute(
                text(
                    "INSERT INTO student_profiles (user_id) VALUES (CAST(:user_id AS uuid)) "
                    "ON CONFLICT (user_id) DO NOTHING"
                ),
                {"user_id": user_id},
            )

            active_rows = connection.execute(
                text(
                    "SELECT scope FROM consents WHERE user_id = CAST(:user_id AS uuid) "
                    "AND revoked_at IS NULL FOR UPDATE"
                ),
                {"user_id": user_id},
            ).scalars().all()
            active = set(active_rows)
            for scope in active - consents:
                connection.execute(
                    text(
                        "UPDATE consents SET revoked_at = now() "
                        "WHERE user_id = CAST(:user_id AS uuid) AND scope = :scope AND revoked_at IS NULL"
                    ),
                    {"user_id": user_id, "scope": scope},
                )
            for scope in consents - active:
                connection.execute(
                    text(
                        "INSERT INTO consents (user_id, scope) "
                        "VALUES (CAST(:user_id AS uuid), :scope)"
                    ),
                    {"user_id": user_id, "scope": scope},
                )
            user = connection.execute(
                text(
                    "SELECT id, role::text AS role, plan::text AS plan, full_name, email, "
                    "date_of_birth, wilaya, commune, ui_language "
                    "FROM users WHERE id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id},
            ).mappings().one()
            bundle = _profile_bundle(connection, user_id)
            consents_result = sorted(consents)
    except IntegrityError as exc:
        raise ProfileConflict("Account details conflict with an existing account") from exc
    except DatabaseUnavailable:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not save account details") from exc

    result = dict(user)
    result["id"] = str(result["id"])
    return {**result, "consents": consents_result, "completeness": bundle["completeness"]}, created


def update_account_language(user_id: str, ui_language: str) -> None:
    try:
        with get_engine().begin() as connection:
            result = connection.execute(
                text(
                    "UPDATE users SET ui_language = :ui_language "
                    "WHERE id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id, "ui_language": ui_language},
            )
            if result.rowcount != 1:
                raise ProfileNotFound
    except (ProfileNotFound, DatabaseUnavailable):
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not update the interface language") from exc


def get_account(user_id: str) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            user = connection.execute(
                text(
                    "SELECT id, role::text AS role, plan::text AS plan, full_name, email, "
                    "date_of_birth, wilaya, commune, ui_language "
                    "FROM users WHERE id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id},
            ).mappings().first()
            if not user:
                raise ProfileNotFound
            active_consents = connection.execute(
                text(
                    "SELECT scope FROM consents WHERE user_id = CAST(:user_id AS uuid) "
                    "AND revoked_at IS NULL ORDER BY scope"
                ),
                {"user_id": user_id},
            ).scalars().all()
            bundle = _profile_bundle(connection, user_id)
    except (ProfileNotFound, DatabaseUnavailable):
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read account details") from exc

    result = dict(user)
    result["id"] = str(result["id"])
    return {
        **result,
        "consents": list(active_consents),
        "completeness": bundle["completeness"],
    }


def get_profile(user_id: str) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            return _profile_bundle(connection, user_id)
    except DatabaseUnavailable:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read the student profile") from exc


def _is_confirmable(value: Any) -> bool:
    return _has_value("", value)


def update_profile(user_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    if not updates or not set(updates).issubset(UPDATE_FIELDS):
        raise ValueError("No valid profile fields were provided")

    values = dict(updates)
    certificates = values.pop("certificates", None)
    query_fields = [f"{field} = :{field}" for field in values if field not in {"yearly_avgs", "certificates"}]
    if "yearly_avgs" in values:
        query_fields.append("yearly_avgs = CAST(:yearly_avgs AS jsonb)")
        values["yearly_avgs"] = json.dumps(values["yearly_avgs"])
    query_fields.extend(("confirmed_at = NULL", "updated_at = now()"))

    try:
        with get_engine().begin() as connection:
            user_exists = connection.execute(
                text("SELECT 1 FROM users WHERE id = CAST(:user_id AS uuid) FOR UPDATE"),
                {"user_id": user_id},
            ).first()
            if not user_exists:
                raise ProfileNotFound
            connection.execute(
                text(
                    "INSERT INTO student_profiles (user_id) VALUES (CAST(:user_id AS uuid)) "
                    "ON CONFLICT (user_id) DO NOTHING"
                ),
                {"user_id": user_id},
            )
            params = {**values, "user_id": user_id}
            connection.execute(
                text(
                    f"UPDATE student_profiles SET {', '.join(query_fields)} "
                    "WHERE user_id = CAST(:user_id AS uuid)"
                ),
                params,
            )

            for field, value in updates.items():
                if field == "certificates":
                    value = certificates
                status = "confirmed" if _is_confirmable(value) else "missing"
                connection.execute(
                    text(
                        "INSERT INTO profile_field_meta (user_id, field, source, confidence, excerpt, status) "
                        "VALUES (CAST(:user_id AS uuid), :field, 'manual', NULL, NULL, :status) "
                        "ON CONFLICT (user_id, field) DO UPDATE SET source = 'manual', confidence = NULL, "
                        "excerpt = NULL, status = EXCLUDED.status"
                    ),
                    {"user_id": user_id, "field": field, "status": status},
                )
            profile = _profile_row(connection, user_id)
            metadata = _field_meta(connection, user_id)
            _missing, completeness = _missing_and_completeness(profile, metadata)
            connection.execute(
                text(
                    "UPDATE student_profiles SET completeness = :completeness "
                    "WHERE user_id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id, "completeness": completeness},
            )
            return _profile_bundle(connection, user_id)
    except (ProfileNotFound, DatabaseUnavailable):
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not update the student profile") from exc


def confirm_profile(user_id: str) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            bundle = _profile_bundle(connection, user_id)
            uploads = connection.execute(
                text(
                    "SELECT id, file_path FROM cv_uploads "
                    "WHERE user_id = CAST(:user_id AS uuid) AND deleted_at IS NULL"
                ),
                {"user_id": user_id},
            ).mappings().all()
    except DatabaseUnavailable:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not prepare profile confirmation") from exc

    if bundle["missing"]:
        raise ProfileIncomplete(bundle["missing"])

    paths = [upload["file_path"] for upload in uploads if upload["file_path"]]
    if paths:
        _remove_storage_objects("cv", paths)

    try:
        with get_engine().begin() as connection:
            connection.execute(
                text(
                    "UPDATE cv_uploads SET deleted_at = COALESCE(deleted_at, now()), file_path = NULL "
                    "WHERE user_id = CAST(:user_id AS uuid) AND deleted_at IS NULL"
                ),
                {"user_id": user_id},
            )
            connection.execute(
                text(
                    "UPDATE student_profiles SET confirmed_at = COALESCE(confirmed_at, now()), "
                    "completeness = 100, updated_at = now() "
                    "WHERE user_id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id},
            )
        return get_profile(user_id)
    except (ProfileNotFound, DatabaseUnavailable):
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not confirm the student profile") from exc


def get_next_question(user_id: str, language: str) -> dict[str, Any]:
    bundle = get_profile(user_id)
    profile = bundle["profile"]
    metadata = {field["field"]: field for field in bundle["fields"]}
    questions = _questions(language)
    candidates: list[str] = []

    for field in ("bac_stream", "bac_avg", "level"):
        if not _confirmed(field, profile, metadata):
            candidates.append(field)
    if profile.get("level") in LEVELS_REQUIRING_MAJOR and not _confirmed("major", profile, metadata):
        candidates.append("major")

    for field in ("budget_dzd",):
        if not _confirmed(field, profile, metadata):
            candidates.append(field)

    if not candidates:
        return {"field": None, "question": None, "type": None, "options": None, "remaining": 0}

    field = candidates[0]
    item = questions[field]
    return {
        "field": field,
        "question": item["question"],
        "type": item["type"],
        "options": item.get("options"),
        "remaining": len(candidates),
    }


def _questions(language: str) -> dict[str, dict[str, Any]]:
    if language == "ar":
        return {
            "bac_year": {"question": "في أي سنة حصلت على شهادة البكالوريا؟", "type": "number"},
            "bac_stream": {"question": "ما هو شُعبتك في البكالوريا؟", "type": "text"},
            "bac_avg": {"question": "ما هو معدلك في البكالوريا من 20؟", "type": "number"},
            "level": {"question": "ما هو مستواك الدراسي الحالي؟", "type": "select", "options": ["bac", "L1", "L2", "L3", "M1", "M2"]},
            "major": {"question": "ما هو تخصصك الدراسي؟", "type": "text"},
            "language": {
                "question": "ما مستواك في الفرنسية أو الإنجليزية؟",
                "type": "language_level",
                "options": [
                    *[
                        {"field": field, "levels": ["A1", "A2", "B1", "B2", "C1", "C2"]}
                        for field in ("lang_fr", "lang_en", "lang_de", "lang_tr")
                    ],
                ],
            },
            "lang_fr": {"question": "ما مستواك في الفرنسية؟", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
            "lang_en": {"question": "ما مستواك في الإنجليزية؟", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
            "lang_de": {"question": "ما مستواك في الألمانية؟", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
            "lang_tr": {"question": "ما مستواك في التركية؟", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
            "budget_dzd": {"question": "ما الميزانية السنوية التي يمكن لعائلتك تخصيصها للدراسة بالدينار؟", "type": "number"},
            "has_guarantor": {"question": "هل لديك كفيل مالي؟", "type": "boolean", "options": [True, False]},
            "target_countries": {"question": "ما البلدان التي تفضل الدراسة فيها؟", "type": "multiselect", "options": ["FR", "DE", "TR"]},
            "target_fields": {"question": "ما المجالات التي ترغب في دراستها؟", "type": "multiselect"},
            "study_languages": {"question": "ما لغات الدراسة التي تفضلها؟", "type": "multiselect", "options": ["fr", "en", "de", "tr"]},
            "target_level": {"question": "ما المستوى الدراسي الذي تستهدفه؟", "type": "select", "options": ["L1", "L3", "M1", "M2"]},
        }
    return {
        "bac_year": {"question": "En quelle année avez-vous obtenu le baccalauréat ?", "type": "number"},
        "bac_stream": {"question": "Quelle est votre filière au baccalauréat ?", "type": "text"},
        "bac_avg": {"question": "Quelle est votre moyenne au baccalauréat sur 20 ?", "type": "number"},
        "level": {"question": "Quel est votre niveau d’études actuel ?", "type": "select", "options": ["bac", "L1", "L2", "L3", "M1", "M2"]},
        "major": {"question": "Quelle est votre spécialité ?", "type": "text"},
        "language": {
            "question": "Quel est votre niveau en français ou en anglais ?",
            "type": "language_level",
            "options": [
                *[
                    {"field": field, "levels": ["A1", "A2", "B1", "B2", "C1", "C2"]}
                    for field in ("lang_fr", "lang_en", "lang_de", "lang_tr")
                ],
            ],
        },
        "lang_fr": {"question": "Quel est votre niveau de français ?", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
        "lang_en": {"question": "Quel est votre niveau d’anglais ?", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
        "lang_de": {"question": "Quel est votre niveau d’allemand ?", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
        "lang_tr": {"question": "Quel est votre niveau de turc ?", "type": "select", "options": ["A1", "A2", "B1", "B2", "C1", "C2"]},
        "budget_dzd": {"question": "Quel budget annuel votre famille peut-elle consacrer à vos études (en dinars) ?", "type": "number"},
        "has_guarantor": {"question": "Avez-vous un garant financier ?", "type": "boolean", "options": [True, False]},
        "target_countries": {"question": "Dans quels pays souhaitez-vous étudier ?", "type": "multiselect", "options": ["FR", "DE", "TR"]},
        "target_fields": {"question": "Quels domaines souhaitez-vous étudier ?", "type": "multiselect"},
        "study_languages": {"question": "Quelles langues d’enseignement préférez-vous ?", "type": "multiselect", "options": ["fr", "en", "de", "tr"]},
        "target_level": {"question": "Quel niveau d’études visez-vous ?", "type": "select", "options": ["L1", "L3", "M1", "M2"]},
    }


def _supabase_admin_client() -> Any:
    url = get_setting("SUPABASE_URL")
    service_key = get_setting("SUPABASE_SERVICE_KEY")
    if not url or not service_key:
        raise ExternalAccountServiceUnavailable("Supabase admin configuration is unavailable")
    try:
        return create_client(
            url,
            service_key,
            options=ClientOptions(auto_refresh_token=False, persist_session=False),
        )
    except Exception as exc:
        raise ExternalAccountServiceUnavailable("Supabase admin configuration is unavailable") from exc


def _remove_storage_objects(bucket: str, paths: list[str], client: Any | None = None) -> None:
    if not paths:
        return
    admin_client = client or _supabase_admin_client()
    try:
        admin_client.storage.from_(bucket).remove(sorted(set(paths)))
    except Exception as exc:
        raise ExternalAccountServiceUnavailable("Supabase Storage could not delete the user's files") from exc


def delete_account(user_id: str) -> None:
    """Remove private files, application rows, then the Supabase Auth identity."""
    client = _supabase_admin_client()
    try:
        with get_engine().connect() as connection:
            cv_paths = connection.execute(
                text("SELECT file_path FROM cv_uploads WHERE user_id = CAST(:user_id AS uuid)"),
                {"user_id": user_id},
            ).scalars().all()
            document_paths = connection.execute(
                text("SELECT file_path FROM documents WHERE user_id = CAST(:user_id AS uuid)"),
                {"user_id": user_id},
            ).scalars().all()
    except DatabaseUnavailable:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not prepare account deletion") from exc

    _remove_storage_objects("cv", [path for path in cv_paths if path], client)
    _remove_storage_objects("documents", [path for path in document_paths if path], client)

    try:
        with get_engine().begin() as connection:
            connection.execute(
                text("DELETE FROM users WHERE id = CAST(:user_id AS uuid)"),
                {"user_id": user_id},
            )
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not remove account data") from exc

    try:
        client.auth.admin.delete_user(user_id)
    except Exception as exc:
        raise ExternalAccountServiceUnavailable("Supabase Auth could not delete the user") from exc
