"""Weekly catalogue import worker for XLSX/CSV and AI-extracted PDF/DOCX rows."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import unicodedata
from datetime import date, datetime
from typing import Any
from openpyxl import load_workbook
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import get_engine
from app.services.ai_cache import get_cached_json, set_cached_json
from app.services.storage import download_private_file


ALIASES = {
    "institution": {"institution", "university", "universite", "school", "etablissement"},
    "country": {"country", "country_code", "pays", "code_pays"},
    "city": {"city", "ville"},
    "title": {"title", "program", "programme", "formation", "intitule"},
    "level": {"level", "niveau"},
    "language": {"language", "langue"},
    "min_avg": {"min_avg", "minimum_average", "moyenne_min", "moyenne_minimale"},
    "required_lang_level": {"required_lang_level", "language_level", "niveau_langue"},
    "eligible_streams": {"eligible_streams", "streams", "filieres_eligibles", "filieres"},
    "field_family": {"field_family", "field", "domaine", "specialite"},
    "tuition_eur": {"tuition_eur", "tuition", "frais_scolarite", "frais_eur"},
    "application_fee_eur": {"application_fee_eur", "application_fee", "frais_candidature"},
    "deadline": {"deadline", "date_limite", "date_butoir"},
    "intake": {"intake", "rentree", "session"},
    "source_url": {"source_url", "url", "source", "lien"},
}
HEADER_TO_FIELD = {alias: field for field, aliases in ALIASES.items() for alias in aliases}
IMPORT_FIELDS = tuple(ALIASES)


def _slug(value: Any) -> str:
    value = unicodedata.normalize("NFKD", str(value or "").strip().casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "_", value).strip("_")


def _json_value(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if hasattr(value, "item"):
        return value.item()
    return value


def _parse_rows(file_type: str, content: bytes) -> list[tuple[int, dict[str, Any], dict[str, str]]]:
    if file_type == "xlsx":
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        sheet = workbook.active
        data = list(sheet.iter_rows(values_only=True))
        if not data:
            return []
        headers = [str(item or "").strip() for item in data[0]]
        output = []
        for row_index, raw in enumerate(data[1:], start=2):
            raw_map = {headers[i]: _json_value(raw[i]) for i in range(min(len(headers), len(raw))) if headers[i]}
            output.append((row_index, raw_map, {key: f"sheet row {row_index}, column {key}" for key in raw_map}))
        return output
    if file_type == "csv":
        decoded = content.decode("utf-8-sig")
        dialect = csv.Sniffer().sniff(decoded[:4096], delimiters=",;\t") if decoded.strip() else csv.excel
        reader = csv.DictReader(io.StringIO(decoded), dialect=dialect)
        return [
            (index, dict(row), {key: f"sheet row {index}, column {key}" for key in row if key})
            for index, row in enumerate(reader, start=2)
        ]
    # AI-06 owns the extraction prompt. Rows still pass through the same validators below.
    if file_type in {"pdf", "docx"}:
        if file_type == "pdf":
            import fitz

            document = fitz.open(stream=content, filetype="pdf")
            pages = [(index + 1, page.get_text()) for index, page in enumerate(document)]
            joined = "\n".join(f"[PAGE {number}]\n{text}" for number, text in pages)
        else:
            from docx import Document

            document = Document(io.BytesIO(content))
            joined = "\n".join(paragraph.text for paragraph in document.paragraphs)
        from app.ai.import_rows import extract_program_rows

        rows = extract_program_rows(joined, file_type)
        return [
            (index, {key: value for key, value in row.items() if key not in {"source_ref", "problems"}},
             {key: row.get("source_ref", f"{file_type} row {index}") for key in row if key not in {"source_ref", "problems"}})
            for index, row in enumerate(rows, start=1)
            if isinstance(row, dict)
        ]
    raise ValueError("Unsupported import file type")


def _normalize_row(raw: dict[str, Any], source_map: dict[str, str], row_index: int) -> tuple[dict[str, Any], dict[str, str], list[str]]:
    values: dict[str, Any] = {}
    sources: dict[str, str] = {}
    errors: list[str] = []
    for raw_key, raw_value in raw.items():
        key = _slug(raw_key)
        field = key if key in ALIASES else HEADER_TO_FIELD.get(key)
        if field:
            values[field] = _json_value(raw_value)
            sources[field] = source_map.get(raw_key, f"sheet row {row_index}, column {raw_key}")
    country_aliases = {"france": "FR", "allemagne": "DE", "germany": "DE", "turquie": "TR", "turkey": "TR"}
    level_aliases = {"licence 1": "L1", "license 1": "L1", "licence 3": "L3", "license 3": "L3",
                     "master 1": "M1", "master 2": "M2", "bachelor": "L1"}
    language_aliases = {"francais": "fr", "french": "fr", "anglais": "en", "english": "en",
                        "allemand": "de", "german": "de", "turc": "tr", "turkish": "tr"}
    if "country" in values:
        country = _slug(values["country"])
        values["country"] = country_aliases.get(country, country.upper())
    if "level" in values:
        level = _slug(values["level"])
        values["level"] = level_aliases.get(level, str(values["level"]).strip().upper())
    if "language" in values:
        language = _slug(values["language"])
        values["language"] = language_aliases.get(language, str(values["language"]).strip().lower())
    if isinstance(values.get("eligible_streams"), str):
        values["eligible_streams"] = [item.strip() for item in re.split(r"[,;|]", values["eligible_streams"]) if item.strip()]
    for field in ("tuition_eur", "application_fee_eur", "min_avg"):
        if field in values and values[field] not in (None, ""):
            try:
                values[field] = float(str(values[field]).replace(",", "."))
            except ValueError:
                errors.append(f"{field} must be numeric")
    if values.get("deadline"):
        try:
            values["deadline"] = date.fromisoformat(str(values["deadline"])[:10]).isoformat()
        except ValueError:
            errors.append("deadline must be an ISO date")
    required = ("institution", "country", "city", "title", "level", "language", "source_url")
    for field in required:
        if not values.get(field):
            errors.append(f"{field} is required")
    if values.get("country") and (len(values["country"]) != 2 or not values["country"].isalpha()):
        errors.append("country must be a two-letter code")
    if values.get("level") and values["level"] not in {"L1", "L3", "M1", "M2"}:
        errors.append("level must be L1, L3, M1, or M2")
    if values.get("language") and values["language"] not in {"fr", "en", "de", "tr"}:
        errors.append("language must be fr, en, de, or tr")
    url = str(values.get("source_url", ""))
    if url and not url.startswith(("https://", "http://")):
        errors.append("source_url must be an http(s) URL")
    return values, sources, errors


def process_program_import(import_id: str) -> None:
    try:
        with get_engine().begin() as connection:
            record = connection.execute(
                text("SELECT id, file_path, file_type FROM program_imports WHERE id = CAST(:id AS uuid) FOR UPDATE"),
                {"id": import_id},
            ).mappings().first()
            if not record:
                return
            connection.execute(text("UPDATE program_imports SET status = 'running', error = NULL WHERE id = CAST(:id AS uuid)"), {"id": import_id})
        content = download_private_file("imports", record["file_path"])
        digest = hashlib.sha256(content).hexdigest()
        cached_rows = get_cached_json("program_import", digest)
        if cached_rows is None:
            rows = _parse_rows(record["file_type"], content)
            set_cached_json("program_import", digest, rows)
        else:
            rows = [(int(item[0]), item[1], item[2]) for item in cached_rows]
        with get_engine().begin() as connection:
            for row_index, raw, source_map in rows:
                values, sources, errors = _normalize_row(raw, source_map, row_index)
                match_id = None
                if not errors:
                    match_id = connection.execute(
                        text("SELECT p.id FROM programs p JOIN institutions i ON i.id = p.institution_id "
                             "WHERE lower(i.name) = lower(:institution) AND lower(i.city) = lower(:city) "
                             "AND i.country_code = :country AND lower(p.title) = lower(:title) AND p.level = :level LIMIT 1"),
                        {"institution": values["institution"], "city": values["city"], "country": values["country"],
                         "title": values["title"], "level": values["level"]},
                    ).scalar_one_or_none()
                action = "skip" if errors else "update" if match_id else "new"
                connection.execute(
                    text("INSERT INTO program_import_rows (import_id, row_index, values, sources, match_program_id, action, errors) "
                         "VALUES (CAST(:id AS uuid), :row_index, CAST(:values AS jsonb), CAST(:sources AS jsonb), "
                         "CAST(:match_id AS uuid), :action, CAST(:errors AS jsonb))"),
                    {"id": import_id, "row_index": row_index, "values": json.dumps(values, ensure_ascii=False),
                     "sources": json.dumps(sources, ensure_ascii=False), "match_id": str(match_id) if match_id else None,
                     "action": action, "errors": json.dumps(errors, ensure_ascii=False)},
                )
            connection.execute(
                text("UPDATE program_imports SET status = 'done', rows_found = :count WHERE id = CAST(:id AS uuid)"),
                {"id": import_id, "count": len(rows)},
            )
    except Exception as exc:
        try:
            with get_engine().begin() as connection:
                connection.execute(
                    text("UPDATE program_imports SET status = 'failed', error = :error WHERE id = CAST(:id AS uuid)"),
                    {"id": import_id, "error": f"IMPORT_FAILED: {type(exc).__name__}"},
                )
        except SQLAlchemyError:
            pass
        raise
