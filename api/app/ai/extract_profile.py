"""AI-02: CV / transcript -> profile fields (with status, confidence, excerpt)."""
import os
import re

from app.ai.client import LLMClient, load_prompt
from app.ai.files import file_to_images, file_to_text
from app.ai.schemas import ProfileExtraction

REQUIRED = ["bac_year", "bac_stream", "bac_avg", "level", "major", "lang_fr", "lang_en", "lang_de", "lang_tr",
            "budget_dzd", "target_countries", "target_level"]


def to_number(v):
    """'15,10' -> 15.1 ; '15.10/20' -> 15.1 ; None stays None."""
    if v is None or isinstance(v, (int, float)):
        return v
    m = re.search(r"\d+(?:[.,]\d+)?", str(v))
    return float(m.group().replace(",", ".")) if m else None


def status_of(confidence: float, value) -> str:
    if value in (None, ""):
        return "missing"
    return "extracted" if confidence >= 0.8 else "to_confirm"


def extract_profile(data: bytes, filename: str, user_id: str | None = None) -> dict:
    version, system = load_prompt("extract_profile")
    llm = LLMClient()
    use_vision = bool(os.environ.get("AI_MODEL_VISION")) and filename.lower().endswith((".jpg", ".jpeg", ".png"))
    if use_vision:
        result = llm.complete_json("cv_extract", os.environ["AI_MODEL_VISION"], version, system,
                                   "Extract the profile from this document.", ProfileExtraction,
                                   user_id=user_id, images=file_to_images(data, filename))
    else:
        text = file_to_text(data, filename)[:15000]
        result = llm.complete_json("cv_extract", os.environ["AI_MODEL_TEXT"], version, system,
                                   "Document:\n" + text, ProfileExtraction, user_id=user_id)
    return to_api_shape(result)


def to_api_shape(r: ProfileExtraction) -> dict:
    """Builds the exact JSON of GET /profile/cv/{id} (plan section 9.2)."""
    fields = []
    for name in ["bac_year", "bac_stream", "bac_avg", "level", "major", "institution"]:
        f = getattr(r, name)
        value = to_number(f.value) if name in ("bac_avg", "bac_year") else f.value
        if name == "bac_year" and value is not None:
            value = int(value)
        fields.append({"field": name, "value": value, "status": status_of(f.confidence, value),
                       "confidence": f.confidence if value is not None else 0, "excerpt": f.excerpt})
    # language certificates -> lang_fr / lang_en
    for lang, keys in {"lang_fr": ("DELF", "DALF", "TCF", "TEF"),
                       "lang_en": ("IELTS", "TOEFL", "CAMBRIDGE", "DUOLINGO"),
                       "lang_de": ("GOETHE", "TESTDAF", "DSH"),
                       "lang_tr": ("TOMER", "TÖMER")}.items():
        cert = next((c for c in r.language_certificates if c.name.upper().startswith(keys)), None)
        fields.append({"field": lang, "value": cert.level if cert else None,
                       "status": "to_confirm" if cert else "missing",
                       "confidence": 0.8 if cert else 0, "excerpt": cert.excerpt if cert else None})
    found = {f["field"] for f in fields if f["status"] != "missing"}
    return {"status": "done", "fields": fields, "missing": [f for f in REQUIRED if f not in found]}
