"""Deterministic agency trust and recommendation scoring (rules R5/R6)."""

from __future__ import annotations

import math
import unicodedata
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import DatabaseUnavailable, get_engine


TRUST_POINTS = {
    "rc_verified": 20,
    "physical_office": 15,
    "written_contract": 15,
    "refund_policy": 15,
    "published_prices": 10,
    "verified_outcomes": 15,
    "no_misleading_ads": 10,
}


class AgencyNotFound(LookupError):
    """Agency is not present in the catalogue."""


def _normalize(value: Any) -> str:
    value = unicodedata.normalize("NFKD", str(value or "")).casefold()
    return "".join(char for char in value if not unicodedata.combining(char)).strip()


def _distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    earth_radius = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    delta_p = math.radians(lat2 - lat1)
    delta_l = math.radians(lng2 - lng1)
    value = math.sin(delta_p / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(delta_l / 2) ** 2
    return earth_radius * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def trust_breakdown(signals: list[dict[str, Any]], verified_outcome_count: int) -> tuple[int, list[dict[str, Any]], list[dict[str, Any]]]:
    by_signal = {item["signal"]: item for item in signals if not item["ai_flag"] or item["admin_confirmed"]}
    breakdown = []
    warnings = []
    score = 0
    for signal, points in TRUST_POINTS.items():
        item = by_signal.get(signal)
        status = item["status"] if item else "missing"
        if signal == "verified_outcomes":
            status = "ok" if verified_outcome_count >= 5 else "missing"
        earned = points if status == "ok" else 0
        score += earned
        if item and status == "warning":
                warnings.append({
                    "signal": signal,
                    "evidence_url": item.get("evidence_url"),
                    "note": item.get("note"),
                })
        breakdown.append(
            {"signal": signal, "status": status, "points": earned, "evidence_url": item["evidence_url"] if item else None}
        )
    return score, breakdown, warnings


def _distance(user: dict[str, Any], agency: dict[str, Any], wilayas: dict[str, dict[str, Any]]) -> dict[str, Any]:
    same_wilaya = str(user.get("wilaya") or "").strip() == str(agency["wilaya_code"])
    student_wilaya = wilayas.get(_normalize(user.get("wilaya"))) or wilayas.get(str(user.get("wilaya") or ""))
    agency_wilaya = wilayas.get(str(agency["wilaya_code"]))
    if student_wilaya and agency_wilaya:
        same_wilaya = int(student_wilaya["code"]) == int(agency_wilaya["code"])
    if same_wilaya and user.get("commune") and agency.get("commune") and _normalize(user["commune"]) == _normalize(agency["commune"]):
        return {"label": "same_commune", "km": None, "score": 1.0}
    if same_wilaya:
        return {"label": "same_wilaya", "km": None, "score": 0.7}
    if student_wilaya and agency_wilaya:
        km = _distance_km(float(student_wilaya["lat"]), float(student_wilaya["lng"]), float(agency_wilaya["lat"]), float(agency_wilaya["lng"]))
        return {"label": "nearby" if km < 150 else "far", "km": round(km), "score": 0.4 if km < 150 else 0.1}
    return {"label": "far", "km": None, "score": 0.1}


def _agency_items(connection: Any, user_id: str, country: str | None, service: str | None, show_low: bool) -> tuple[list[dict[str, Any]], int]:
    user = connection.execute(
        text("SELECT wilaya, commune, ui_language FROM users WHERE id = CAST(:id AS uuid)"), {"id": user_id}
    ).mappings().first()
    if not user:
        raise AgencyNotFound
    profile = connection.execute(
        text("SELECT target_countries FROM student_profiles WHERE user_id = CAST(:id AS uuid)"), {"id": user_id}
    ).mappings().first()
    countries = [country.upper()] if country else [str(code).upper() for code in (profile["target_countries"] if profile else [])]
    agencies = connection.execute(
        text(
            "SELECT DISTINCT ON (a.id) a.id, a.name, a.wilaya_code, w.name AS wilaya, a.commune, a.countries, a.lat, a.lng, a.rc_verified, "
            "a.contacts, s.service, s.price_dzd FROM agencies a JOIN wilayas w ON w.code = a.wilaya_code "
            "JOIN agency_services s ON s.agency_id = a.id AND s.published = true "
            "WHERE (cardinality(CAST(:countries AS text[])) = 0 OR a.countries && CAST(:countries AS text[])) "
            "AND (:service IS NULL OR s.service = :service) ORDER BY a.id, s.price_dzd"
        ),
        {"countries": countries, "service": service},
    ).mappings().all()
    signals = connection.execute(
        text("SELECT agency_id, signal, status::text AS status, evidence_url, note, ai_flag, admin_confirmed "
             "FROM agency_signals WHERE ai_flag = false OR admin_confirmed = true")
    ).mappings().all()
    signals_by_id: dict[str, list[dict[str, Any]]] = {}
    for signal in signals:
        signals_by_id.setdefault(str(signal["agency_id"]), []).append(dict(signal))
    outcome_rows = connection.execute(
        text("SELECT agency_id, count(*) FILTER (WHERE outcome = 'accepted') AS accepted, count(*) AS students "
             "FROM agency_outcomes WHERE verified = true GROUP BY agency_id")
    ).mappings().all()
    outcomes = {str(row["agency_id"]): dict(row) for row in outcome_rows}
    global_outcomes = connection.execute(
        text("SELECT count(*) FILTER (WHERE outcome = 'accepted') AS accepted, count(*) AS total "
             "FROM agency_outcomes WHERE verified = true")
    ).mappings().one()
    p0 = float(global_outcomes["accepted"] / global_outcomes["total"]) if global_outcomes["total"] else 0.5
    min_trust_value = connection.execute(text("SELECT value FROM matching_config WHERE key='agency_min_trust'")).scalar_one_or_none()
    min_trust = int(min_trust_value) if min_trust_value is not None else 40
    medians: dict[str, float] = {}
    for row in connection.execute(text("SELECT service, percentile_cont(0.5) WITHIN GROUP (ORDER BY price_dzd) AS median "
                                         "FROM agency_services WHERE published = true GROUP BY service")).mappings():
        medians[row["service"]] = float(row["median"])
    wilaya_rows = connection.execute(text("SELECT code, name, lat, lng FROM wilayas")).mappings().all()
    wilayas: dict[str, dict[str, Any]] = {}
    for row in wilaya_rows:
        value = dict(row)
        wilayas[str(value["code"])] = value
        wilayas[_normalize(value["name"])] = value

    items = []
    hidden = 0
    for agency_row in agencies:
        agency = dict(agency_row)
        agency_id = str(agency["id"])
        outcome = outcomes.get(agency_id, {"accepted": 0, "students": 0})
        agency_signals = signals_by_id.get(agency_id, [])
        if agency["rc_verified"] and not any(signal["signal"] == "rc_verified" for signal in agency_signals):
            agency_signals = [*agency_signals, {"signal": "rc_verified", "status": "ok", "evidence_url": None, "note": None, "ai_flag": False, "admin_confirmed": True}]
        trust, breakdown, warnings = trust_breakdown(agency_signals, int(outcome["students"]))
        if trust < min_trust and not show_low:
            hidden += 1
            continue
        median = medians.get(agency["service"])
        price = int(agency["price_dzd"])
        price_score = 1.0 if not median or price <= median else max(0.0, 1 - (price - median) / median)
        distance = _distance(dict(user), agency, wilayas)
        students = int(outcome["students"])
        accepted = int(outcome["accepted"])
        rate = (accepted + 5 * p0) / (students + 5)
        rank = round(35 * trust / 100 + 25 * rate + 20 * price_score + 20 * distance["score"])
        price_percent = round((price - median) / median * 100) if median else 0
        reasons = []
        lang = "ar" if user["ui_language"] == "ar" else "fr"
        if trust >= 70:
            reasons.append("Plusieurs garanties sont vérifiées." if lang == "fr" else "عدة ضمانات موثقة.")
        elif trust >= 40:
            reasons.append("Des garanties sont documentées." if lang == "fr" else "بعض الضمانات موثقة.")
        else:
            reasons.append("Niveau de confiance faible : vérifiez les avertissements." if lang == "fr" else "مستوى الثقة منخفض؛ راجع التحذيرات.")
            warnings.append({"signal": "low_trust", "evidence_url": None, "note": "Review this agency's signals before choosing." if lang == "en" else ("Vérifiez les garanties avant de choisir." if lang == "fr" else "راجع الضمانات قبل الاختيار.")})
        if price_percent < 0:
            reasons.append(f"{abs(price_percent)} % moins cher que la médiane." if lang == "fr" else f"أقل من متوسط السوق بنسبة {abs(price_percent)}٪.")
        elif price_percent == 0:
            reasons.append("Au niveau de la médiane du marché." if lang == "fr" else "السعر عند متوسط السوق.")
        else:
            reasons.append(f"{price_percent} % au-dessus de la médiane." if lang == "fr" else f"أعلى من متوسط السوق بنسبة {price_percent}٪.")
        reasons.append(
            (f"{round(rate * 100)} % d'admission sur {students} étudiants." if lang == "fr" else f"نسبة القبول {round(rate * 100)}٪ من {students} طالبًا.") if students >= 5 else
            ((f"Proche de votre wilaya ({distance['km']} km)." if lang == "fr" else f"قريبة من ولايتك ({distance['km']} كم).") if distance["km"] is not None else ("Agences classées selon les informations disponibles." if lang == "fr" else "ترتيب الوكالات حسب المعلومات المتاحة."))
        )
        items.append(
            {
                "agency_id": agency_id,
                "name": agency["name"],
                "wilaya": agency["wilaya"],
                "rank": rank,
                "trust_score": trust,
                "trust_breakdown": breakdown,
                "price": {"service": agency["service"], "price_dzd": price, "median_dzd": median, "vs_median_pct": price_percent},
                "distance": {"label": distance["label"], "km": distance["km"]},
                "success": {"rate_adjusted": round(rate, 4) if students >= 5 else None, "accepted": accepted, "students": students, "shown": students >= 5},
                "warnings": warnings,
                "reasons": reasons[:3],
            }
        )
    items.sort(key=lambda item: (-item["rank"], -item["trust_score"], item["price"]["price_dzd"], item["name"].casefold()))
    return items, hidden


def list_agencies(user_id: str, country: str | None, service: str | None, show_low: bool) -> dict[str, Any]:
    try:
        with get_engine().connect() as connection:
            items, hidden = _agency_items(connection, user_id, country, service, show_low)
            if not items and not country and not service:
                return {"items": [], "hidden_low_trust": hidden}
            return {"items": items, "hidden_low_trust": hidden}
    except AgencyNotFound:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not rank agencies") from exc


def locked_agency_count(user_id: str, country: str | None) -> int:
    try:
        with get_engine().connect() as connection:
            user = connection.execute(text("SELECT wilaya FROM users WHERE id = CAST(:id AS uuid)"), {"id": user_id}).mappings().first()
            if not user:
                return 0
            profile = connection.execute(text("SELECT target_countries FROM student_profiles WHERE user_id = CAST(:id AS uuid)"), {"id": user_id}).mappings().first()
            countries = [country.upper()] if country else [str(code).upper() for code in (profile["target_countries"] if profile else [])]
            return int(connection.execute(
                text("SELECT count(*) FROM agencies a WHERE a.countries && CAST(:countries AS text[]) "
                     "AND (a.wilaya_code::text = :wilaya OR EXISTS (SELECT 1 FROM wilayas w WHERE w.code = a.wilaya_code AND lower(w.name) = lower(:wilaya)))"),
                {"countries": countries, "wilaya": str(user["wilaya"] or "")},
            ).scalar_one()) if countries else 0
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not count available agencies") from exc


def get_agency_detail(user_id: str, agency_id: UUID) -> dict[str, Any]:
    try:
        with get_engine().begin() as connection:
            item_rows, _ = _agency_items(connection, user_id, None, None, True)
            item = next((value for value in item_rows if value["agency_id"] == str(agency_id)), None)
            if not item:
                raise AgencyNotFound
            agency = connection.execute(
                text("SELECT id, name, wilaya_code, commune, countries, contacts FROM agencies WHERE id = CAST(:id AS uuid)"),
                {"id": str(agency_id)},
            ).mappings().first()
            item["contacts"] = agency["contacts"]
            connection.execute(
                text("INSERT INTO audit_logs (actor_id, action, target, meta) "
                     "VALUES (CAST(:user_id AS uuid), 'agency_contact_view', :target, '{}'::jsonb)"),
                {"user_id": user_id, "target": str(agency_id)},
            )
            return item
    except AgencyNotFound:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not read agency details") from exc


def compare_agencies(user_id: str, agency_ids: list[UUID]) -> list[dict[str, Any]]:
    try:
        with get_engine().connect() as connection:
            items, _ = _agency_items(connection, user_id, None, None, True)
            by_id = {item["agency_id"]: item for item in items}
            selected = [by_id.get(str(agency_id)) for agency_id in agency_ids]
            if any(item is None for item in selected):
                raise AgencyNotFound
            return selected
    except AgencyNotFound:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not compare agencies") from exc
