"""AI-02 eval. Run from api/:  python -m tests.ai_evals.eval_cv
Needs data/sample_cvs/*.pdf and data/sample_cvs/expected.json from DD-06, like:
{"cv_01.pdf": {"bac_year": 2022, "bac_avg": 15.1, "bac_stream": "math", "level": "L3", "major": "informatique"}}"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from app.ai.extract_profile import extract_profile

load_dotenv("../.env")
folder = Path("../data/sample_cvs")
expected = json.loads((folder / "expected.json").read_text(encoding="utf-8"))

correct = total = filled = 0
for name, truth in expected.items():
    out = extract_profile((folder / name).read_bytes(), name)
    got = {f["field"]: f["value"] for f in out["fields"]}
    for field, want in truth.items():
        total += 1
        ok = str(got.get(field)).strip().lower() == str(want).strip().lower()
        correct += ok
        filled += got.get(field) is not None
        if not ok:
            print(f"  {name} {field}: expected {want!r}, got {got.get(field)!r}")

print(f"\nACCURACY: {correct}/{total} = {correct / total:.0%}   (target >= 90%)")
print(f"AUTO-FILL: {filled}/{total} = {filled / total:.0%}   (target >= 60%)")