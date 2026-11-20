"""AI-04: the LLM only READS the document. Plain code decides the issues."""
import os
import unicodedata
from datetime import date

from app.ai.client import LLMClient, load_prompt
from app.ai.files import file_to_images, file_to_text
from app.ai.schemas import DocumentExtraction


def normalize_name(s: str | None) -> str:
    """'Belkacem-El Hadi' and 'BELKACEM EL HADI' -> 'BELKACEMELHADI' (accents, case, spaces, hyphens ignored)."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return "".join(ch for ch in s.upper() if ch.isalpha())


def read_document(data: bytes, filename: str, doc_type: str, user_id=None) -> DocumentExtraction:
    version, system = load_prompt("check_document")
    llm = LLMClient()
    user = f"Document type: {doc_type}. Extract the fields."
    is_image_or_pdf = filename.lower().endswith((".jpg", ".jpeg", ".png", ".pdf"))
    if is_image_or_pdf and os.environ.get("AI_MODEL_VISION"):
        return llm.complete_json("doc_check", os.environ["AI_MODEL_VISION"], version, system, user,
                                 DocumentExtraction, user_id=user_id, images=file_to_images(data, filename))
    text = file_to_text(data, filename)[:8000]
    return llm.complete_json("doc_check", os.environ["AI_MODEL_TEXT"], version, system,
                             user + "\n\n" + text, DocumentExtraction, user_id=user_id)


def find_issues(doc: DocumentExtraction, profile: dict, passport: DocumentExtraction | None,
                today: date | None = None) -> list[dict]:
    """profile = confirmed student profile {last_name, first_name, birth_date}.
    passport = the student's passport extraction (to compare names), or None."""
    today = today or date.today()
    issues = []
    ref_last = passport.last_name if passport and doc.doc_type != "passport" else profile.get("last_name")
    if doc.last_name and ref_last and normalize_name(doc.last_name) != normalize_name(ref_last):
        issues.append({"code": "NAME_MISMATCH",
                       "message": f"Le nom diffère : {ref_last} / {doc.last_name}.",
                       "fix": "Demandez un document corrigé ou une attestation de concordance."})
    if doc.birth_date and profile.get("birth_date") and doc.birth_date != profile["birth_date"]:
        issues.append({"code": "BIRTH_DATE_MISMATCH",
                       "message": f"Date de naissance différente : {doc.birth_date} / {profile['birth_date']}.",
                       "fix": "Vérifiez votre profil ou demandez un document corrigé."})
    if doc.doc_type == "passport":
        if not doc.expiry_date:
            issues.append({"code": "EXPIRY_UNREADABLE", "message": "Date d'expiration illisible.",
                           "fix": "Téléversez une photo plus nette de la page d'identité."})
        else:
            exp = date.fromisoformat(doc.expiry_date)
            if exp < today:
                issues.append({"code": "EXPIRED", "message": f"Passeport expiré le {doc.expiry_date}.",
                               "fix": "Renouvelez votre passeport avant de candidater."})
            elif (exp - today).days < 365:
                issues.append({"code": "EXPIRES_SOON", "message": f"Passeport valide moins d'un an ({doc.expiry_date}).",
                               "fix": "Les visas demandent souvent plus d'un an de validité : pensez au renouvellement."})
    return issues