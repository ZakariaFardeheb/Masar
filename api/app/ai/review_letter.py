"""AI-05: review a letter without rewriting it, and reject quotes not in the source."""

from __future__ import annotations

import os

from app.ai.client import LLMClient, load_prompt
from app.ai.schemas import LetterReview


def review_letter(letter: str, profile: dict, program: dict, user_id: str | None = None) -> dict:
    if not letter.strip():
        raise ValueError("The motivation letter is empty")
    version, system = load_prompt("review_letter")
    context = f"Profile: {profile}\nProgramme: {program}\nLetter:\n{letter}"
    result = LLMClient().complete_json(
        "letter_review",
        os.environ["AI_MODEL_TEXT"],
        version,
        system,
        context,
        LetterReview,
        user_id=user_id,
    )
    source = " ".join(letter.split())
    feedback = []
    for item in result.feedback:
        quote = " ".join(item.quote.split())
        if not quote or quote not in source or len(quote.split()) > 20:
            continue
        feedback.append(item.model_dump())
    if len(feedback) < 3:
        raise ValueError("Letter review did not return three valid source-backed quotes")
    return {
        "scores": {
            "clarity": result.clarity,
            "consistency": result.consistency,
            "specificity": result.specificity,
            "language": result.language,
            "total": result.clarity + result.consistency + result.specificity + result.language,
        },
        "feedback": feedback[:6],
    }
