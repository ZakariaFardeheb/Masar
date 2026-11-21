"""Catalogue eligibility, score calculation, ranking, and match persistence (rule R2)."""

from __future__ import annotations

import json
import unicodedata
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import DatabaseUnavailable, get_engine
from app.i18n.matching_reasons import matching_reason
from app.services.costs import (
    ExchangeRateUnavailable,
    calculate_total_eur,
    get_current_fx,
    load_cost_items,
    round_dzd,
    select_cost_items,
)


COMPONENTS = ("avg", "lang", "budget", "field", "prefs")
CEFR_VALUE = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}
ALGIERS = ZoneInfo("Africa/Algiers")


class MatchingConfigurationUnavailable(RuntimeError):
    """Weights, thresholds, or family data have not been seeded or configured."""


class ProfileNotConfirmed(RuntimeError):
    """Matching is locked until the student confirms all required fields."""


def _normalize(value: Any) -> str:
    value = str(value or "").strip().casefold()
    return "".join(
        char for char in unicodedata.normalize("NFKD", value) if not unicodedata.combining(char)
    )


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def is_program_eligible(
    profile: dict[str, Any], program: dict[str, Any], *, today: date
) -> bool:
    target_level = profile.get("target_level")
    if not target_level or target_level != program.get("level"):
        return False
    if program.get("deadline") and program["deadline"] < today:
        return False
    eligible_streams = program.get("eligible_streams") or []
    if eligible_streams:
        stream = _normalize(profile.get("bac_stream"))
        if not stream or stream not in {_normalize(value) for value in eligible_streams}:
            return False
    return True


def _academic_average(profile: dict[str, Any]) -> Any:
    if profile.get("bac_avg") is not None:
        return profile["bac_avg"]
    yearly_avgs = profile.get("yearly_avgs") or []
    if yearly_avgs:
        return yearly_avgs[-1].get("avg")
    return None


def _average_score(profile: dict[str, Any], program: dict[str, Any]) -> tuple[float, Any]:
    average = _academic_average(profile)
    minimum = program.get("min_avg")
    if average is None or minimum is None:
        return 0.5, average
    return clamp(0.5 + (float(average) - float(minimum)) / 4), average


def _language_score(profile: dict[str, Any], program: dict[str, Any]) -> tuple[float, Any]:
    required = program.get("required_lang_level")
    if required is None:
        return 1.0, None
    field = {"fr": "lang_fr", "en": "lang_en", "de": "lang_de", "tr": "lang_tr"}.get(program.get("language"))
    current = profile.get(field) if field else None
    if current not in CEFR_VALUE or required not in CEFR_VALUE:
        return 0.0, current
    difference = CEFR_VALUE[current] - CEFR_VALUE[required]
    return (1.0 if difference >= 0 else 0.5 if difference == -1 else 0.0), current


def _field_score(
    profile: dict[str, Any], program: dict[str, Any], families: dict[str, Any]
) -> float:
    program_field = _normalize(program.get("field_family"))
    student_fields = [
        _normalize(value)
        for value in [*(profile.get("target_fields") or []), profile.get("major")]
        if value
    ]
    if not program_field or not student_fields:
        return 0.0
    if program_field in student_fields:
        return 1.0

    for family_name, raw_synonyms in families.items():
        synonyms = {_normalize(family_name)}
        if isinstance(raw_synonyms, list):
            synonyms.update(_normalize(value) for value in raw_synonyms)
        program_in_family = program_field in synonyms
        student_in_family = any(value in synonyms for value in student_fields)
        if program_in_family and student_in_family:
            return 0.5
    return 0.0


def calculate_components(
    profile: dict[str, Any],
    program: dict[str, Any],
    cost_year_dzd: int | None,
    field_families: dict[str, Any],
) -> tuple[dict[str, float], dict[str, Any]]:
    average_score, average = _average_score(profile, program)
    language_score, student_language = _language_score(profile, program)
    budget = profile.get("budget_dzd")
    if cost_year_dzd is None:
        budget_score = 0.0
    elif budget is None:
        budget_score = 0.0
    elif budget <= 0:
        budget_score = 1.0 if cost_year_dzd <= 0 else 0.0
    else:
        budget_score = clamp(1 - (cost_year_dzd - budget) / budget)

    field_score = _field_score(profile, program, field_families)
    country_preferred = str(program.get("country_code", "")).strip().upper() in {
        str(country).strip().upper() for country in profile.get("target_countries") or []
    }
    language_preferred = str(program.get("language", "")).lower() in {
        str(language).lower() for language in profile.get("study_languages") or []
    }
    preference_score = (float(country_preferred) + float(language_preferred)) / 2

    return (
        {
            "avg": average_score,
            "lang": language_score,
            "budget": budget_score,
            "field": field_score,
            "prefs": preference_score,
        },
        {
            "average": average,
            "min_avg": program.get("min_avg"),
            "student_language": student_language,
            "required_language": program.get("required_lang_level"),
            "field_family": program.get("field_family"),
            "country_preferred": country_preferred,
            "language_preferred": language_preferred,
            "cost_missing": cost_year_dzd is None,
        },
    )


def score_program(
    profile: dict[str, Any],
    program: dict[str, Any],
    cost_year_dzd: int | None,
    config: dict[str, Any],
    language: str = "fr",
) -> dict[str, Any]:
    weights = config["weights"]
    total_weight = sum(float(weights[key]) for key in COMPONENTS)
    components, context = calculate_components(
        profile, program, cost_year_dzd, config["field_families"]
    )
    raw_score = sum(float(weights[key]) * components[key] for key in COMPONENTS)
    normalized_score = raw_score / total_weight * 100
    score = max(0, min(100, round(normalized_score)))
    bands = config["bands"]
    chance = "high" if score >= bands["high"] else "medium" if score >= bands["medium"] else "low"

    strongest = sorted(COMPONENTS, key=lambda key: components[key], reverse=True)[:2]
    weakest = sorted(COMPONENTS, key=lambda key: components[key])[:2]
    reasons = {
        "plus": [matching_reason(key, components[key], context, language) for key in strongest],
        "minus": [matching_reason(key, components[key], context, language) for key in weakest],
    }
    return {"score": score, "chance": chance, "components": components, "reasons": reasons}


def _load_matching_config(connection: Any) -> dict[str, Any]:
    rows = connection.execute(
        text(
            "SELECT key, value FROM matching_config "
            "WHERE key IN ('weights', 'bands', 'field_families')"
        )
    ).mappings()
    config = {row["key"]: row["value"] for row in rows}
    if not all(key in config for key in ("weights", "bands", "field_families")):
        raise MatchingConfigurationUnavailable("Matching configuration is incomplete")

    weights = config["weights"]
    bands = config["bands"]
    families = config["field_families"]
    if not isinstance(weights, dict) or not all(key in weights for key in COMPONENTS):
        raise MatchingConfigurationUnavailable("Matching weights are invalid")
    try:
        valid_weights = all(float(weights[key]) >= 0 for key in COMPONENTS) and sum(
            float(weights[key]) for key in COMPONENTS
        ) > 0
    except (TypeError, ValueError):
        valid_weights = False
    if not valid_weights:
        raise MatchingConfigurationUnavailable("Matching weights are invalid")
    if not isinstance(bands, dict) or not {"high", "medium"}.issubset(bands):
        raise MatchingConfigurationUnavailable("Chance thresholds are invalid")
    try:
        valid_bands = 0 <= float(bands["medium"]) < float(bands["high"]) <= 100
    except (TypeError, ValueError):
        valid_bands = False
    if not valid_bands:
        raise MatchingConfigurationUnavailable("Chance thresholds are invalid")
    if not isinstance(families, dict):
        raise MatchingConfigurationUnavailable("Field families are invalid")
    config["bands"] = {key: float(bands[key]) for key in ("high", "medium")}
    return config


def get_ranked_matches(user_id: str, language: str = "fr") -> list[dict[str, Any]]:
    try:
        with get_engine().begin() as connection:
            profile_row = connection.execute(
                text(
                    "SELECT * FROM student_profiles WHERE user_id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id},
            ).mappings().first()
            if not profile_row or profile_row["confirmed_at"] is None:
                raise ProfileNotConfirmed
            profile = dict(profile_row)
            programs = [
                dict(row)
                for row in connection.execute(
                    text(
                        "SELECT p.id, p.title, p.level, p.language, p.min_avg, "
                        "p.required_lang_level, p.eligible_streams, p.field_family, p.deadline, "
                        "p.tuition_eur, p.application_fee_eur, "
                        "i.name AS institution, i.city, i.country_code, c.name AS country_name "
                        "FROM programs p JOIN institutions i ON i.id = p.institution_id "
                        "JOIN countries c ON c.code = i.country_code "
                        "WHERE p.status = 'published'"
                    )
                ).mappings()
            ]
            if not programs:
                connection.execute(
                    text("DELETE FROM matches WHERE user_id = CAST(:user_id AS uuid)"),
                    {"user_id": user_id},
                )
                return []

            config = _load_matching_config(connection)
            fx = get_current_fx(connection)
            cost_rows = load_cost_items(connection, programs, "standard")
            today = datetime.now(ALGIERS).date()
            matches: list[dict[str, Any]] = []
            for program in programs:
                if not is_program_eligible(profile, program, today=today):
                    continue
                selected_costs = select_cost_items(program, cost_rows, "standard")
                total_eur, missing = calculate_total_eur(program, selected_costs)
                cost_dzd = (
                    round_dzd(total_eur * Decimal(str(fx["rate_dzd"]))) if not missing else None
                )
                scored = score_program(profile, program, cost_dzd, config, language)
                matches.append(
                    {
                        "program_id": str(program["id"]),
                        "title": program["title"],
                        "institution": program["institution"],
                        "country": str(program["country_code"]).strip(),
                        "city": program["city"],
                        "level": program["level"],
                        "language": program["language"],
                        "deadline": program["deadline"],
                        "score": scored["score"],
                        "chance": scored["chance"],
                        "cost_year_dzd": cost_dzd,
                        "reasons": scored["reasons"],
                        "components": scored["components"],
                    }
                )

            matches.sort(
                key=lambda item: (
                    -item["score"],
                    item["cost_year_dzd"] is None,
                    item["cost_year_dzd"] or 0,
                    item["title"].casefold(),
                )
            )
            connection.execute(
                text("DELETE FROM matches WHERE user_id = CAST(:user_id AS uuid)"),
                {"user_id": user_id},
            )
            for item in matches:
                connection.execute(
                    text(
                        "INSERT INTO matches (user_id, program_id, score, chance, reasons) "
                        "VALUES (CAST(:user_id AS uuid), CAST(:program_id AS uuid), :score, "
                        ":chance, CAST(:reasons AS jsonb))"
                    ),
                    {
                        "user_id": user_id,
                        "program_id": item["program_id"],
                        "score": item["score"],
                        "chance": item["chance"],
                        "reasons": json.dumps(item["reasons"], ensure_ascii=False),
                    },
                )
            return matches
    except (ProfileNotConfirmed, MatchingConfigurationUnavailable, ExchangeRateUnavailable):
        raise
    except DatabaseUnavailable:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not compute programme matches") from exc
