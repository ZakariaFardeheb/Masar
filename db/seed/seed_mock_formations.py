"""Seed mock catalogue data for local API testing.

Run from the repository root:
    DATABASE_URL='...' .venv/bin/python db/seed/seed_mock_formations.py

The script is idempotent: rerunning it updates existing countries and programmes
without creating duplicates.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[2]
API_ROOT = ROOT / "api"
sys.path.insert(0, str(API_ROOT))

from app.db import DatabaseUnavailable, get_engine


COUNTRIES_FILE = ROOT / "data" / "countries.csv"
PROGRAMMES_FILE = ROOT / "data" / "programmes.csv"
COSTS_FILE = ROOT / "data" / "costs_fallback.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def seed_countries(connection) -> int:
    count = 0
    for row in read_csv(COUNTRIES_FILE):
        connection.execute(
            text(
                """
                INSERT INTO countries (
                    code, name, procedure, visa_requirements,
                    financial_proof_rule, source_url, updated_at
                )
                VALUES (
                    :code, :name, :procedure, :visa,
                    :proof, :source_url, CAST(:updated_at AS timestamptz)
                )
                ON CONFLICT (code) DO UPDATE SET
                    name = EXCLUDED.name,
                    procedure = EXCLUDED.procedure,
                    visa_requirements = EXCLUDED.visa_requirements,
                    financial_proof_rule = EXCLUDED.financial_proof_rule,
                    source_url = EXCLUDED.source_url,
                    updated_at = EXCLUDED.updated_at
                """
            ),
            {
                "code": row["code"].strip().upper(),
                "name": row["name_fr"].strip(),
                "procedure": row["procedure"].strip() or None,
                "visa": row["visa_requirements"].strip() or None,
                "proof": row["financial_proof_rule"].strip() or None,
                "source_url": row["source_url"].strip() or None,
                "updated_at": f"{row['updated_at'].strip()}T00:00:00Z",
            },
        )
        count += 1
    return count


def get_institution(connection, name: str, country_code: str, city: str, institution_type: str):
    institution = connection.execute(
        text(
            """
            SELECT id FROM institutions
            WHERE name = :name AND city = :city
            """
        ),
        {"name": name, "city": city},
    ).mappings().first()
    if institution:
        institution_id = institution["id"]
        connection.execute(
            text(
                """
                UPDATE institutions
                SET country_code = :country_code, type = :institution_type
                WHERE id = :institution_id
                """
            ),
            {
                "institution_id": institution_id,
                "country_code": country_code,
                "institution_type": institution_type,
            },
        )
        return institution_id

    return connection.execute(
        text(
            """
            INSERT INTO institutions (name, country_code, city, type)
            VALUES (:name, :country_code, :city, :institution_type)
            RETURNING id
            """
        ),
        {
            "name": name,
            "country_code": country_code,
            "city": city,
            "institution_type": institution_type,
        },
    ).scalar_one()


def seed_programmes(connection) -> tuple[int, int]:
    inserted = 0
    updated = 0

    for row in read_csv(PROGRAMMES_FILE):
        if row["in_seed"].strip().lower() != "y":
            continue

        institution_id = get_institution(
            connection,
            row["institution"].strip(),
            row["country"].strip().upper(),
            row["city"].strip(),
            row["institution_type"].strip(),
        )
        params = {
            "institution_id": institution_id,
            "title": row["title"].strip(),
            "level": row["level"].strip(),
            "language": row["language"].strip(),
            "min_avg": float(row["min_avg"]) if row["min_avg"].strip() else None,
            "required_lang_level": row["required_lang_level"].strip() or None,
            "eligible_streams": row["eligible_streams"].strip().split(";") if row["eligible_streams"].strip() else [],
            "field_family": row["field_family"].strip() or None,
            "tuition_eur": float(row["tuition_eur"]),
            "application_fee_eur": float(row["application_fee_eur"]),
            "deadline": row["deadline"].strip() or None,
            "intake": row["intake"].strip() or None,
            "source_url": row["source_url"].strip(),
            "source_ref": row["demo_role"].strip() or None,
            "verified_at": f"{row['verified_at'].strip()}T12:00:00Z",
        }

        existing = connection.execute(
            text(
                """
                SELECT id FROM programs
                WHERE institution_id = :institution_id
                  AND title = :title
                  AND level = :level
                """
            ),
            params,
        ).first()

        if existing:
            connection.execute(
                text(
                    """
                    UPDATE programs SET
                        language = :language,
                        min_avg = :min_avg,
                        required_lang_level = :required_lang_level,
                        eligible_streams = CAST(:eligible_streams AS text[]),
                        field_family = :field_family,
                        tuition_eur = :tuition_eur,
                        application_fee_eur = :application_fee_eur,
                        deadline = CAST(:deadline AS date),
                        intake = :intake,
                        source_url = :source_url,
                        source_ref = :source_ref,
                        verified_at = CAST(:verified_at AS timestamptz),
                        status = 'published',
                        updated_at = now()
                    WHERE id = :program_id
                    """
                ),
                {**params, "eligible_streams": params["eligible_streams"], "program_id": existing.id},
            )
            updated += 1
        else:
            connection.execute(
                text(
                    """
                    INSERT INTO programs (
                        institution_id, title, level, language, min_avg,
                        required_lang_level, eligible_streams, field_family,
                        tuition_eur, application_fee_eur, deadline, intake,
                        source_url, source_ref, verified_at, status
                    )
                    VALUES (
                        :institution_id, :title, :level, :language, :min_avg,
                        :required_lang_level, CAST(:eligible_streams AS text[]), :field_family,
                        :tuition_eur, :application_fee_eur, CAST(:deadline AS date), :intake,
                        :source_url, :source_ref, CAST(:verified_at AS timestamptz), 'published'
                    )
                    """
                ),
                params,
            )
            inserted += 1

    return inserted, updated


def seed_costs(connection) -> int:
    count = 0
    for row in read_csv(COSTS_FILE):
        country_code = row["country_code"].strip().upper()
        city = row["city"].strip() or None
        amount = float(row["amount_eur"])
        amount_min = float(row["amount_min"]) if row["amount_min"].strip() else None
        amount_max = float(row["amount_max"]) if row["amount_max"].strip() else None
        sample_size = int(row["sample_size"]) if row["sample_size"].strip() else None
        source_urls = [item.strip() for item in row["source_urls"].split(";") if item.strip()]

        if city is None:
            existing = connection.execute(
                text(
                    """
                    SELECT id FROM cost_items
                    WHERE country_code = :country_code
                      AND city IS NULL
                      AND category = :category
                      AND scenario = :scenario
                    """
                ),
                {
                    "country_code": country_code,
                    "category": row["category"].strip(),
                    "scenario": row["scenario"].strip(),
                },
            ).first()
            if existing:
                connection.execute(
                    text(
                        """
                        UPDATE cost_items SET
                            period = :period,
                            amount_eur = :amount_eur,
                            amount_min = :amount_min,
                            amount_max = :amount_max,
                            sample_size = :sample_size,
                            source_urls = :source_urls,
                            origin = 'seed',
                            refreshed_at = now()
                        WHERE id = :cost_id
                        """
                    ),
                    {
                        "cost_id": existing.id,
                        "period": row["period"].strip(),
                        "amount_eur": amount,
                        "amount_min": amount_min,
                        "amount_max": amount_max,
                        "sample_size": sample_size,
                        "source_urls": source_urls,
                    },
                )
                count += 1
                continue

        connection.execute(
            text(
                """
                INSERT INTO cost_items (
                    country_code, city, category, scenario, period,
                    amount_eur, amount_min, amount_max, sample_size,
                    source_urls, origin
                )
                VALUES (
                    :country_code, :city, :category, :scenario, :period,
                    :amount_eur, :amount_min, :amount_max, :sample_size,
                    :source_urls, 'seed'
                )
                ON CONFLICT (country_code, city, category, scenario) DO UPDATE SET
                    period = EXCLUDED.period,
                    amount_eur = EXCLUDED.amount_eur,
                    amount_min = EXCLUDED.amount_min,
                    amount_max = EXCLUDED.amount_max,
                    sample_size = EXCLUDED.sample_size,
                    source_urls = EXCLUDED.source_urls,
                    origin = 'seed',
                    refreshed_at = now()
                """
            ),
            {
                "country_code": country_code,
                "city": city,
                "category": row["category"].strip(),
                "scenario": row["scenario"].strip(),
                "period": row["period"].strip(),
                "amount_eur": amount,
                "amount_min": amount_min,
                "amount_max": amount_max,
                "sample_size": sample_size,
                "source_urls": source_urls,
            },
        )
        count += 1
    return count


def seed_matching(connection) -> int:
    rows = [
        (
            "weights",
            {
                "avg": 35,
                "lang": 25,
                "budget": 20,
                "field": 10,
                "prefs": 10,
            },
        ),
        (
            "bands",
            {"high": 75, "medium": 50},
        ),
        (
            "field_families",
            {
                "computer_science": ["software", "data", "ai", "informatics"],
                "engineering": ["mechanical", "civil", "electrical"],
                "maths_physics": ["mathematics", "physics"],
                "biology_health": ["biology", "medicine", "health"],
                "business_economics": ["economics", "management", "business"],
                "law_politics": ["law", "politics"],
                "languages_humanities": ["languages", "humanities"],
                "architecture_design": ["architecture", "design"],
            },
        ),
        (
            "agency_margin",
            {"default": 0.12},
        ),
        (
            "fair_use",
            {"docs_per_day": 10},
        ),
    ]

    for key, value in rows:
        connection.execute(
            text(
                """
                INSERT INTO matching_config (key, value)
                VALUES (:key, CAST(:value AS jsonb))
                ON CONFLICT (key) DO UPDATE SET
                    value = EXCLUDED.value,
                    updated_at = now()
                """
            ),
            {"key": key, "value": __import__("json").dumps(value)},
        )
    return len(rows)


def seed_fx(connection) -> int:
    connection.execute(
        text(
            """
            INSERT INTO fx_rates (
                currency, rate_dzd, rate_type, source, is_override, fetched_at
            )
            SELECT 'EUR', 150.0, 'official', 'api', false, now()
            WHERE NOT EXISTS (
                SELECT 1 FROM fx_rates
                WHERE currency = 'EUR'
                  AND fetched_at >= now() - interval '1 day'
            )
            """
        )
    )
    return 1


def main() -> None:
    try:
        engine = get_engine()
        with engine.begin() as connection:
            countries = seed_countries(connection)
            inserted, updated = seed_programmes(connection)
            costs = seed_costs(connection)
            matching_rows = seed_matching(connection)
            seed_fx(connection)
    except DatabaseUnavailable as exc:
        raise SystemExit(f"Database unavailable: {exc}") from exc
    except Exception as exc:
        raise SystemExit(f"Seed failed: {exc}") from exc

    print(f"Seeded {countries} countries")
    print(f"Formations: {inserted} inserted, {updated} updated")
    print(f"Seeded or updated {costs} cost rows")
    print(f"Seeded or updated {matching_rows} matching configuration rows")


if __name__ == "__main__":
    main()
