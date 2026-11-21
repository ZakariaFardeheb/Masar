"""AI-06: weekly offers file -> draft programme rows (the admin reviews and publishes)."""
import csv
import os
import re
import unicodedata
from datetime import date, datetime
from io import BytesIO, StringIO

import pymupdf
from openpyxl import load_workbook

from app.ai.client import LLMClient, load_prompt
from app.ai.schemas import ProgramRows

# Column names we may meet in the file -> our field name. Add synonyms when you see new ones.
HEADER_MAP = {
    "title": ["titre", "formation", "programme", "program", "intitule", "master", "licence"],
    "institution": ["universite", "university", "etablissement", "ecole", "institution"],
    "country": ["pays", "country"],
    "city": ["ville", "city"],
    "level": ["niveau", "level", "cycle"],
    "language": ["langue", "language", "langue d'enseignement"],
    "tuition_eur": ["frais", "tuition", "frais d'inscription", "prix", "cout"],
    "min_avg": ["moyenne", "moyenne minimale", "min avg", "note minimale"],
    "deadline": ["date limite", "deadline", "cloture", "date de cloture"],
    "source_url": ["lien", "url", "source", "site"],
}
COUNTRY = {"france": "FR", "allemagne": "DE", "germany": "DE", "turquie": "TR", "turkey": "TR"}


def _clean(s) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def map_headers(columns) -> dict:
    """{'Intitulé de la formation': 'title', ...}  Unknown columns are ignored."""
    mapping = {}
    for col in columns:
        c = _clean(col)
        for field, words in HEADER_MAP.items():
            if field not in mapping.values() and any(w in c for w in words):
                mapping[col] = field
                break
    return mapping


def rows_from_xlsx(data: bytes, filename: str) -> list[dict]:
    if filename.lower().endswith(".csv"):
        text = data.decode("utf-8-sig")
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t") if text.strip() else csv.excel
        table = list(csv.DictReader(StringIO(text), dialect=dialect))
        headers = list(table[0]) if table else []
        raw_rows = [(index + 2, row) for index, row in enumerate(table)]
    else:
        sheet = load_workbook(BytesIO(data), read_only=True, data_only=True).active
        records = list(sheet.iter_rows(values_only=True))
        headers = [str(value or "") for value in records[0]] if records else []
        raw_rows = [
            (index + 2, {headers[col]: value for col, value in enumerate(record) if col < len(headers) and headers[col]})
            for index, record in enumerate(records[1:])
        ]
    mapping = map_headers(headers)
    return [
        normalize_row({mapping[key]: value for key, value in row.items() if key in mapping} | {"source_ref": f"row {index}"})
        for index, row in raw_rows
    ]


def rows_from_pdf(data: bytes, user_id=None) -> list[dict]:
    version, system = load_prompt("import_rows")
    llm = LLMClient()
    rows = []
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        for n, page in enumerate(pdf, start=1):
            res = llm.complete_json("import_rows", os.environ["AI_MODEL_TEXT"], version, system,
                                    f"Page {n}:\n{page.get_text()}", ProgramRows, user_id=user_id)
            for r in res.rows:
                row = r.model_dump()
                row["source_ref"] = f"page {n}"
                rows.append(normalize_row(row))
    return rows


def normalize_row(row: dict) -> dict:
    if row.get("country") and len(str(row["country"])) > 2:
        row["country"] = COUNTRY.get(_clean(row["country"]), row["country"])
    for k in ("tuition_eur", "min_avg"):
        if isinstance(row.get(k), str):
            m = re.search(r"\d+(?:[.,]\d+)?", row[k].replace(" ", ""))
            row[k] = float(m.group().replace(",", ".")) if m else None
    if row.get("deadline") is not None:
        try:
            raw = row["deadline"]
            if isinstance(raw, datetime):
                parsed = raw.date()
            elif isinstance(raw, date):
                parsed = raw
            else:
                parsed = None
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
                    try:
                        parsed = datetime.strptime(str(raw).strip()[:10], fmt).date()
                        break
                    except ValueError:
                        continue
                if parsed is None:
                    raise ValueError("unsupported date")
            row["deadline"] = parsed.isoformat()
        except (ValueError, TypeError):
            row["deadline"] = None
    row["problems"] = [f for f in ("title", "institution", "country", "level", "deadline") if not row.get(f)]
    return row


def match_existing(rows: list[dict], existing: list[dict]) -> list[dict]:
    """existing = programmes already in the DB. Marks each row 'new' or 'update' (+ program_id)."""
    key = lambda p: (_clean(p.get("institution")), _clean(p.get("title")), _clean(p.get("level")))
    index = {key(p): p for p in existing}
    for r in rows:
        old = index.get(key(r))
        r["change"] = "update" if old else "new"
        r["program_id"] = old["id"] if old else None
    return rows


def extract_import(data: bytes, filename: str, existing: list[dict], user_id=None) -> list[dict]:
    if filename.lower().endswith((".xlsx", ".xls", ".csv")):
        rows = rows_from_xlsx(data, filename)   # no AI needed = free + reliable (demo path)
    elif filename.lower().endswith(".pdf"):
        rows = rows_from_pdf(data, user_id)
    else:
        raise ValueError("Use XLSX, CSV or PDF")
    return match_existing(rows, existing)


def extract_program_rows(text: str, source_type: str, user_id=None) -> list[dict]:
    """Extract rows from text already read from a PDF or DOCX file."""
    version, system = load_prompt("import_rows")
    result = LLMClient().complete_json(
        "import_rows", os.environ["AI_MODEL_TEXT"], version, system,
        f"Source type: {source_type}\n\n{text}", ProgramRows, user_id=user_id,
    )
    rows = []
    for index, model in enumerate(result.rows, start=1):
        row = model.model_dump(exclude_none=True)
        row["source_ref"] = f"{source_type} row {index}"
        rows.append(normalize_row(row))
    return rows
