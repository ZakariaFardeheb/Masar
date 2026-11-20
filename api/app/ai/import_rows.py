"""AI-06: weekly offers file -> draft programme rows (the admin reviews and publishes)."""
import io
import os
import re
import unicodedata

import pandas as pd
import pymupdf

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
    df = pd.read_csv(io.BytesIO(data)) if filename.lower().endswith(".csv") else pd.read_excel(io.BytesIO(data))
    mapping = map_headers(df.columns)
    df = df.rename(columns=mapping)[list(mapping.values())]
    rows = []
    for i, r in df.iterrows():
        row = {k: (None if pd.isna(v) else v) for k, v in r.to_dict().items()}
        row["source_ref"] = f"row {i + 2}"  # +2 = header line + Excel starts at 1
        rows.append(normalize_row(row))
    return rows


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
            row["deadline"] = pd.to_datetime(row["deadline"], dayfirst=True).date().isoformat()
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