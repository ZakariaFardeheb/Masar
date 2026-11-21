"""First-year EUR cost aggregation and DZD conversion (rule R3)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any, Iterable
from uuid import UUID

from sqlalchemy import bindparam, text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import SQLAlchemyError

from app.db import DatabaseUnavailable, get_engine


COST_CATEGORIES = ("housing", "living", "insurance", "visa", "flight", "startup")
_LABELS = {
    "fr": {
        "tuition": "Frais de scolarité",
        "application_fee": "Frais de candidature",
        "housing": "Logement étudiant",
        "living": "Vie courante",
        "insurance": "Assurance",
        "visa": "Visa",
        "flight": "Vol",
        "startup": "Installation",
    },
    "ar": {
        "tuition": "الرسوم الدراسية",
        "application_fee": "رسوم التقديم",
        "housing": "السكن الطلابي",
        "living": "المعيشة اليومية",
        "insurance": "التأمين",
        "visa": "التأشيرة",
        "flight": "تذكرة السفر",
        "startup": "تكاليف الاستقرار الأولية",
    },
}


class CostProgramNotFound(LookupError):
    """No published program exists with the requested id."""


class ExchangeRateUnavailable(RuntimeError):
    """No valid EUR/DZD rate has been stored yet."""


def _decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("A monetary value must be numeric") from exc


def round_dzd(amount: Decimal) -> int:
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def annualize_eur(amount_eur: Any, period: str) -> Decimal:
    amount = _decimal(amount_eur)
    if amount < 0:
        raise ValueError("Cost amounts cannot be negative")
    if period == "month":
        return amount * 12
    if period in {"year", "once"}:
        return amount
    raise ValueError(f"Unsupported cost period: {period}")


def load_cost_items(
    connection: Connection,
    programs: Iterable[dict[str, Any]],
    scenario: str,
) -> list[dict[str, Any]]:
    country_codes = sorted({str(program["country_code"]).strip() for program in programs})
    if not country_codes:
        return []
    statement = text(
        "SELECT id, country_code, city, category, scenario, period, amount_eur, amount_min, "
        "amount_max, sample_size, source_urls, origin::text AS origin, admin_verified, "
        "needs_review, refreshed_at FROM cost_items "
        "WHERE country_code IN :country_codes AND scenario = :scenario"
    ).bindparams(bindparam("country_codes", expanding=True))
    try:
        rows = connection.execute(
            statement,
            {"country_codes": country_codes, "scenario": scenario},
        ).mappings()
        return [dict(row) for row in rows]
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read the cost catalogue") from exc


def get_current_fx(connection: Connection) -> dict[str, Any]:
    try:
        row = connection.execute(
            text(
                "SELECT rate_dzd, rate_type, source, is_override, fetched_at "
                "FROM fx_rates WHERE currency = 'EUR' ORDER BY fetched_at DESC LIMIT 1"
            )
        ).mappings().first()
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read the exchange rate") from exc
    if not row or _decimal(row["rate_dzd"]) <= 0:
        raise ExchangeRateUnavailable("No valid EUR/DZD rate is available")
    return dict(row)


def select_cost_items(
    program: dict[str, Any], cost_rows: Iterable[dict[str, Any]], scenario: str
) -> dict[str, dict[str, Any]]:
    country = str(program["country_code"]).strip()
    city = str(program["city"]).strip().casefold()
    selected: dict[str, dict[str, Any]] = {}
    for row in cost_rows:
        if str(row["country_code"]).strip() != country or row["scenario"] != scenario:
            continue
        row_city = row["city"]
        if row_city is not None and str(row_city).strip().casefold() != city:
            continue
        current = selected.get(row["category"])
        specificity = 1 if row_city is not None else 0
        current_specificity = 1 if current and current["city"] is not None else 0
        if current is None or specificity > current_specificity or (
            specificity == current_specificity
            and row["refreshed_at"] > current["refreshed_at"]
        ):
            selected[row["category"]] = row
    return selected


def calculate_total_eur(
    program: dict[str, Any], selected_costs: dict[str, dict[str, Any]]
) -> tuple[Decimal, list[str]]:
    total = _decimal(program.get("tuition_eur", 0)) + _decimal(
        program.get("application_fee_eur", 0)
    )
    missing: list[str] = []
    for category in COST_CATEGORIES:
        row = selected_costs.get(category)
        if row is None:
            missing.append(category)
            continue
        total += annualize_eur(row["amount_eur"], row["period"])
    return total, missing


def build_cost_response(
    program: dict[str, Any],
    selected_costs: dict[str, dict[str, Any]],
    fx: dict[str, Any],
    *,
    budget_dzd: int | None,
    agency_margin: Any | None,
    scenario: str = "standard",
    language: str = "fr",
    now: datetime | None = None,
) -> dict[str, Any]:
    lang = "ar" if language == "ar" else "fr"
    labels = _LABELS[lang]
    rate = _decimal(fx["rate_dzd"])
    total_eur, missing = calculate_total_eur(program, selected_costs)
    complete = not missing
    items: list[dict[str, Any]] = []

    fixed_items = (
        ("tuition", program.get("tuition_eur", 0)),
        ("application_fee", program.get("application_fee_eur", 0)),
    )
    for category, amount in fixed_items:
        amount_eur = _decimal(amount or 0)
        items.append(
            {
                "category": category,
                "label": labels[category],
                "period": "year",
                "amount_eur": amount_eur,
                "amount_dzd": round_dzd(amount_eur * rate),
                "origin": "admin",
                "sources": [program["source_url"]] if program.get("source_url") else [],
                "source_label": program.get("source_url") or "Catalogue officiel",
            }
        )

    current_time = now or datetime.now(timezone.utc)
    cutoff = (current_time.date() - timedelta(days=183))
    needs_verification = set(missing)
    for category in COST_CATEGORIES:
        row = selected_costs.get(category)
        if row is None:
            continue
        amount_eur = _decimal(row["amount_eur"])
        annual_eur = annualize_eur(amount_eur, row["period"])
        refreshed_at = row["refreshed_at"]
        refreshed_date = refreshed_at.date() if isinstance(refreshed_at, datetime) else refreshed_at
        if row["needs_review"] or (refreshed_date and refreshed_date < cutoff):
            needs_verification.add(category)
        sources = list(row["source_urls"] or [])
        item: dict[str, Any] = {
            "category": category,
            "label": labels[category],
            "period": row["period"],
            "amount_eur": amount_eur,
            "amount_dzd": round_dzd(annual_eur * rate),
            "origin": row["origin"],
            "sources": sources,
            "source_label": sources[0] if sources else ("Estimation IA" if row["origin"] == "ai" else "Catalogue de coûts"),
            "sample_size": row["sample_size"],
            "refreshed_at": refreshed_at,
        }
        if row["amount_min"] is not None and row["amount_max"] is not None:
            item["range_eur"] = [_decimal(row["amount_min"]), _decimal(row["amount_max"])]
        if category in {"housing", "insurance"} and row["origin"] == "ai":
            item["estimate_label"] = "AI estimate"
        items.append(item)

    total_dzd = round_dzd(total_eur * rate) if complete else None
    if budget_dzd is None or total_dzd is None:
        affordability = {"status": "unknown", "gap_dzd": None}
    else:
        gap = total_dzd - budget_dzd
        if total_dzd <= budget_dzd:
            affordability_status = "ok"
        elif total_dzd <= budget_dzd * 1.15:
            affordability_status = "tight"
        else:
            affordability_status = "over"
        affordability = {"status": affordability_status, "gap_dzd": gap}

    agency_suggestion = False
    if complete and total_dzd is not None and budget_dzd is not None and agency_margin is not None:
        agency_suggestion = Decimal(budget_dzd) >= Decimal(total_dzd) * (
            Decimal(1) + _decimal(agency_margin)
        )

    proof_rule = str(program.get("financial_proof_rule") or "")
    proof_match = re.search(r"(\d+(?:[.,]\d+)?)\s*€?\s*(?:/|par)\s*mois", proof_rule, flags=re.IGNORECASE)
    return {
        "program_id": str(program["id"]),
        "title": program.get("title"),
        "institution": program.get("institution"),
        "city": program.get("city"),
        "country": str(program.get("country_code", "")).strip(),
        "deadline": program.get("deadline"),
        "verified_at": program.get("verified_at"),
        "scenario": scenario,
        "fx": {
            "rate_dzd": rate,
            "rate_type": fx["rate_type"],
            "source": fx["source"],
            "fetched_at": fx["fetched_at"],
        },
        "items": items,
        "total_dzd": total_dzd,
        "data_complete": complete,
        "missing_categories": missing,
        "budget_dzd": budget_dzd,
        "affordability": affordability,
        "suggestions": [],
        "agency_suggestion": agency_suggestion,
        "needs_verification": sorted(needs_verification),
        "proof_of_funds": {
            "amount_eur_month": float(proof_match.group(1).replace(",", ".")) if proof_match else 0,
            "source": program.get("financial_proof_source") or "Règle officielle de visa",
            "checked": program.get("proof_checked") or "",
        },
    }


def get_program_cost(
    program_id: UUID,
    user_id: str,
    scenario: str,
    language: str,
) -> dict[str, Any]:
    if scenario not in {"budget", "standard", "comfortable"}:
        raise ValueError("Unsupported cost scenario")

    try:
        with get_engine().connect() as connection:
            program = connection.execute(
                text(
                    "SELECT p.id, p.title, p.level, p.language, p.min_avg, p.required_lang_level, "
                    "p.eligible_streams, p.field_family, p.tuition_eur, p.application_fee_eur, "
                    "p.deadline, p.source_url, p.verified_at, i.name AS institution, i.city, "
                    "i.country_code, c.name AS country_name, c.financial_proof_rule, "
                    "c.source_url AS financial_proof_source, c.updated_at AS proof_checked "
                    "FROM programs p JOIN institutions i ON i.id = p.institution_id "
                    "JOIN countries c ON c.code = i.country_code "
                    "WHERE p.id = CAST(:program_id AS uuid) AND p.status = 'published'"
                ),
                {"program_id": str(program_id)},
            ).mappings().first()
            if not program:
                raise CostProgramNotFound
            program = dict(program)
            cost_rows = load_cost_items(connection, [program], scenario)
            selected = select_cost_items(program, cost_rows, scenario)
            fx = get_current_fx(connection)
            profile = connection.execute(
                text(
                    "SELECT budget_dzd FROM student_profiles "
                    "WHERE user_id = CAST(:user_id AS uuid)"
                ),
                {"user_id": user_id},
            ).mappings().first()
            margin_row = connection.execute(
                text("SELECT value FROM matching_config WHERE key = 'agency_margin'")
            ).first()
    except (CostProgramNotFound, ExchangeRateUnavailable, DatabaseUnavailable):
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not prepare the programme cost") from exc

    margin = margin_row[0] if margin_row else None
    response = build_cost_response(
        program,
        selected,
        fx,
        budget_dzd=profile["budget_dzd"] if profile else None,
        agency_margin=margin,
        scenario=scenario,
        language=language,
    )

    if response["affordability"]["status"] == "over":
        try:
            from app.services.matching import get_ranked_matches

            alternatives = get_ranked_matches(user_id, language)
            other_country = [
                match
                for match in alternatives
                if match["country"] != str(program["country_code"]).strip()
                and match["chance"] in {"high", "medium"}
                and match["cost_year_dzd"] is not None
                and match["program_id"] != str(program["id"])
            ]
            response["suggestions"] = [
                {
                    "program_id": match["program_id"],
                    "title": match["title"],
                    "country": match["country"],
                    "city": match["city"],
                    "cost_year_dzd": match["cost_year_dzd"],
                    "chance": match["chance"],
                }
                for match in sorted(other_country, key=lambda item: item["cost_year_dzd"])[:3]
            ]
        except (DatabaseUnavailable, ExchangeRateUnavailable, RuntimeError):
            response["suggestions"] = []
    return response


def record_free_cost_view(user_id: str, program_id: UUID, plan: str) -> None:
    if plan != "free":
        return
    try:
        with get_engine().begin() as connection:
            connection.execute(
                text("SELECT id FROM users WHERE id = CAST(:user_id AS uuid) FOR UPDATE"),
                {"user_id": user_id},
            )
            seen = connection.execute(
                text(
                    "SELECT 1 FROM audit_logs WHERE actor_id = CAST(:user_id AS uuid) "
                    "AND action = 'cost_view' AND target = :program_id LIMIT 1"
                ),
                {"user_id": user_id, "program_id": str(program_id)},
            ).first()
            if not seen:
                count = connection.execute(
                    text(
                        "SELECT count(DISTINCT target) FROM audit_logs "
                        "WHERE actor_id = CAST(:user_id AS uuid) AND action = 'cost_view'"
                    ),
                    {"user_id": user_id},
                ).scalar_one()
                if count >= 1:
                    raise CostPlanRequired
                connection.execute(
                    text(
                        "INSERT INTO audit_logs (actor_id, action, target, meta) "
                        "VALUES (CAST(:user_id AS uuid), 'cost_view', :program_id, '{}'::jsonb)"
                    ),
                    {"user_id": user_id, "program_id": str(program_id)},
                )
    except CostPlanRequired:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not enforce the free cost limit") from exc


class CostPlanRequired(RuntimeError):
    """The free plan has already used its single programme cost view."""
