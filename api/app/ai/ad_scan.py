"""AI-08 (optional): flags suspicious claims; the ADMIN confirms each one."""
import os

from app.ai.client import LLMClient, load_prompt
from app.ai.schemas import AdScan


def scan_ad(ad_text: str) -> list[dict]:
    version, system = load_prompt("ad_scan")
    res = LLMClient().complete_json("ad_scan", os.environ["AI_MODEL_SMALL"], version, system,
                                    "Ad:\n" + ad_text, AdScan)
    return [f.model_dump() for f in res.flags if f.claim.lower() in ad_text.lower()]