"""Whitelisted-source cost research worker with deterministic thresholds and percentiles."""

from __future__ import annotations

import hashlib
import json
import statistics
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import get_engine
from app.services.ai_cache import get_cached_json, set_cached_json


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _source_allowed(url: str, domains: list[str]) -> bool:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    return bool(host) and any(host == domain or host.endswith("." + domain) for domain in domains)


def _normalise_offers(raw: Any, domains: list[str], category: str) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    offers = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict) or not item.get("student_suitable") or item.get("luxury"):
            continue
        url = str(item.get("url") or "")
        if not _source_allowed(url, domains):
            continue
        try:
            amount = float(item["price"])
        except (KeyError, TypeError, ValueError):
            continue
        if amount <= 0:
            continue
        period = str(item.get("period") or "month").lower()
        if category == "housing":
            monthly = amount if period == "month" else amount / 12 if period == "year" else None
            if monthly is None or not 100 <= monthly <= 2000:
                continue
            amount, period = monthly, "month"
        elif period == "month":
            amount, period = amount * 12, "year"
        elif period not in {"year", "once"}:
            continue
        key = (round(amount, 2), url)
        if key in seen:
            continue
        seen.add(key)
        offers.append({"price": amount, "period": period, "url": url})
    return offers


def _scenario_values(values: list[float]) -> dict[str, float]:
    return {
        "budget": _percentile(values, 0.25),
        "standard": statistics.median(values),
        "comfortable": _percentile(values, 0.75),
        "minimum": _percentile(values, 0.10),
        "maximum": _percentile(values, 0.90),
    }


def process_cost_research(job_id: str) -> None:
    try:
        with get_engine().begin() as connection:
            job = connection.execute(
                text("SELECT id, country_code, city, trigger FROM cost_research_jobs WHERE id = CAST(:id AS uuid) FOR UPDATE"),
                {"id": job_id},
            ).mappings().first()
            if not job:
                return
            connection.execute(text("UPDATE cost_research_jobs SET status = 'running', started_at = now(), error = NULL WHERE id = CAST(:id AS uuid)"), {"id": job_id})
            sources = connection.execute(
                text("SELECT domain FROM trusted_sources WHERE active = true AND (country_code IS NULL OR country_code = :country) "
                     "AND (city IS NULL OR lower(city) = lower(:city))"),
                {"country": job["country_code"], "city": job["city"]},
            ).scalars().all()
            research_config = connection.execute(text("SELECT value FROM matching_config WHERE key='cost_research'")).scalar_one_or_none() or {}
            min_offers = max(5, int(research_config.get("min_offers", 5))) if isinstance(research_config, dict) else 5
        domains = [str(domain).lower().removeprefix("www.") for domain in sources]
        if len(domains) == 0:
            raise ValueError("No active trusted sources are configured")
        cache_hash = hashlib.sha256(f"{job['country_code']}:{job['city']}:{','.join(sorted(domains))}".encode()).hexdigest()
        research = get_cached_json("cost_research", cache_hash)
        if research is None:
            from app.ai.cost_research import research_city_costs

            research = research_city_costs(job["city"], job["country_code"], domains)
            set_cached_json("cost_research", cache_hash, research)
        if not isinstance(research, dict):
            raise ValueError("Cost researcher must return a JSON object")
        normalised = {category: _normalise_offers(research.get(category), domains, category) for category in ("housing", "insurance")}
        if any(len(offers) < min_offers for offers in normalised.values()):
            with get_engine().begin() as connection:
                connection.execute(
                    text("UPDATE cost_research_jobs SET status = 'thin', offers = CAST(:offers AS jsonb), "
                         "result = CAST(:result AS jsonb), finished_at = now(), error = 'FEWER_THAN_5_VALID_OFFERS' "
                         "WHERE id = CAST(:id AS uuid)"),
                    {"id": job_id, "offers": json.dumps(normalised), "result": json.dumps({"kept_previous_values": True})},
                )
            return

        summary: dict[str, Any] = {}
        with get_engine().begin() as connection:
            config = research_config
            for category, offers in normalised.items():
                if len(offers) < min_offers:
                    raise ValueError("The configured minimum offer count was not met")
                values = [float(item["price"]) for item in offers]
                scenarios = _scenario_values(values)
                sources_for_category = list(dict.fromkeys(item["url"] for item in offers))
                previous = connection.execute(
                    text("SELECT amount_eur, admin_verified FROM cost_items WHERE country_code = :country "
                         "AND city = :city AND category = :category AND scenario = 'standard' FOR UPDATE"),
                    {"country": job["country_code"], "city": job["city"], "category": category},
                ).mappings().first()
                if previous and previous["admin_verified"]:
                    summary[category] = {"admin_verified_kept": True, "sample_size": len(offers)}
                    continue
                old_standard = float(previous["amount_eur"]) if previous else None
                jump = float(config.get("jump_flag", 0.3)) if isinstance(config, dict) else 0.3
                jump_flag = bool(old_standard and abs(scenarios["standard"] - old_standard) / old_standard > jump)
                for scenario in ("budget", "standard", "comfortable"):
                    amount = scenarios[scenario]
                    current = connection.execute(
                        text("SELECT id, admin_verified FROM cost_items WHERE country_code = :country "
                             "AND city = :city AND category = :category AND scenario = :scenario FOR UPDATE"),
                        {"country": job["country_code"], "city": job["city"], "category": category, "scenario": scenario},
                    ).mappings().first()
                    if current and current["admin_verified"]:
                        continue
                    if current:
                        connection.execute(
                            text("UPDATE cost_items SET period = :period, amount_eur = :amount, amount_min = :min, "
                                 "amount_max = :max, sample_size = :sample, source_urls = :sources, origin = 'ai', "
                                 "needs_review = :review, refreshed_at = now() WHERE id = CAST(:id AS uuid)"),
                            {"id": str(current["id"]), "period": "month" if category == "housing" else "year",
                             "amount": amount, "min": scenarios["minimum"], "max": scenarios["maximum"],
                             "sample": len(offers), "sources": sources_for_category, "review": jump_flag},
                        )
                    else:
                        connection.execute(
                            text("INSERT INTO cost_items (country_code, city, category, scenario, period, amount_eur, "
                                 "amount_min, amount_max, sample_size, source_urls, origin, needs_review) "
                                 "VALUES (:country, :city, :category, :scenario, :period, :amount, :min, :max, :sample, :sources, 'ai', :review)"),
                            {"country": job["country_code"], "city": job["city"], "category": category, "scenario": scenario,
                             "period": "month" if category == "housing" else "year", "amount": amount,
                             "min": scenarios["minimum"], "max": scenarios["maximum"], "sample": len(offers),
                             "sources": sources_for_category, "review": jump_flag},
                        )
                summary[category] = {"sample_size": len(offers), "needs_review": jump_flag, "sources": sources_for_category}
            connection.execute(
                text("UPDATE cost_research_jobs SET status = 'done', offers = CAST(:offers AS jsonb), "
                     "result = CAST(:result AS jsonb), finished_at = now(), error = NULL WHERE id = CAST(:id AS uuid)"),
                {"id": job_id, "offers": json.dumps(normalised), "result": json.dumps(summary, ensure_ascii=False)},
            )
    except Exception as exc:
        try:
            with get_engine().begin() as connection:
                connection.execute(
                    text("UPDATE cost_research_jobs SET status = 'failed', finished_at = now(), error = :error WHERE id = CAST(:id AS uuid)"),
                    {"id": job_id, "error": f"COST_RESEARCH_FAILED: {type(exc).__name__}"},
                )
        except SQLAlchemyError:
            pass
        raise
