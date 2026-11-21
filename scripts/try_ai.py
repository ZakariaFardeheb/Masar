"""Try each AI feature by hand. Run from the repo root, for example:
  python scripts/try_ai.py client
  python scripts/try_ai.py cv       data/sample_cvs/cv_01.pdf
  python scripts/try_ai.py doc      data/sample_docs/passport_expired.jpg passport
  python scripts/try_ai.py letter   data/sample_letters/weak.txt
  python scripts/try_ai.py import   data/programmes_week_47.xlsx
  python scripts/try_ai.py cost     Lyon FR
  python scripts/try_ai.py ad       "Visa garanti à 100% !"
"""
import json
import sys
import csv
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))
load_dotenv(ROOT / "api" / ".env")

cmd, args = sys.argv[1], sys.argv[2:]
show = lambda x: print(json.dumps(x, indent=2, ensure_ascii=False, default=str))

if cmd == "client":
    from app.ai.ad_scan import scan_ad
    show(scan_ad("Agence Soleil : visa garanti à 100 %, paiement avant vendredi !"))
elif cmd == "cv":
    from app.ai.extract_profile import extract_profile
    p = Path(args[0]); show(extract_profile(p.read_bytes(), p.name))
elif cmd == "doc":
    from app.ai.check_document import find_issues, read_document
    p = Path(args[0]); doc = read_document(p.read_bytes(), p.name, args[1])
    show(doc.model_dump())
    show(find_issues(doc, {"last_name": doc.last_name, "birth_date": None}, None, date.today()))
elif cmd == "letter":
    from app.ai.review_letter import review_letter
    from app.ai.files import file_to_text
    p = Path(args[0]); text = file_to_text(p.read_bytes(), p.name)
    show(review_letter(text, {"level": "L3", "major": "informatique"},
                       {"title": "Master Informatique", "institution": "Université de Lyon 1"}))
elif cmd == "import":
    from app.ai.import_rows import extract_import
    p = Path(args[0]); show(extract_import(p.read_bytes(), p.name, existing=[]))
elif cmd == "cost":
    from app.ai.cost_research import research_city
    with (ROOT / "data" / "trusted_sources.csv").open(encoding="utf-8", newline="") as source_file:
        domains = list(dict.fromkeys(row["domain"].strip() for row in csv.DictReader(source_file) if row.get("domain")))
    show(research_city(args[0], args[1], domains, previous=None))
elif cmd == "ad":
    from app.ai.ad_scan import scan_ad
    show(scan_ad(args[0]))
