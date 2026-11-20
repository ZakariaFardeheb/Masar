"""Student programme-match results."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from app.auth import CurrentUser, get_current_user
from app.db import DatabaseUnavailable
from app.services.costs import ExchangeRateUnavailable
from app.services.matching import (
    MatchingConfigurationUnavailable,
    ProfileNotConfirmed,
    get_ranked_matches,
)

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("")
def list_matches(
    country: str | None = None,
    chance: Literal["high", "medium", "low"] | None = None,
    language: Literal["fr", "en", "de", "tr"] | None = None,
    locale: Literal["fr", "ar"] = Query("fr"),
    sort: Literal["score", "cost"] = "score",
    accept_language: str | None = Header(None, alias="Accept-Language"),
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    if user.plan == "free" and (country or chance or language or sort != "score"):
        raise HTTPException(403, detail={"code": "PLAN_REQUIRED", "message": "Filters and sorting require a paid plan."})
    try:
        reason_language = locale if not accept_language else ("ar" if accept_language.lower().startswith("ar") else "fr")
        items = get_ranked_matches(user.id, reason_language)
    except ProfileNotConfirmed as exc:
        raise HTTPException(409, detail={"code": "PROFILE_NOT_CONFIRMED", "message": "Confirm your profile before viewing matches."}) from exc
    except MatchingConfigurationUnavailable as exc:
        raise HTTPException(503, detail={"code": "MATCHING_NOT_CONFIGURED", "message": "Programme matching is not configured yet."}) from exc
    except ExchangeRateUnavailable as exc:
        raise HTTPException(503, detail={"code": "FX_UNAVAILABLE", "message": "Matching is temporarily unavailable."}) from exc
    except DatabaseUnavailable as exc:
        raise HTTPException(503, detail={"code": "DATABASE_UNAVAILABLE", "message": "Matches are temporarily unavailable."}) from exc

    if country:
        items = [item for item in items if item["country"].upper() == country.upper()]
    if chance:
        items = [item for item in items if item["chance"] == chance]
    if language:
        items = [item for item in items if item["language"] == language]
    if sort == "cost":
        items.sort(key=lambda item: (item["cost_year_dzd"] is None, item["cost_year_dzd"] or 0, -item["score"]))
    visible = items if user.plan in {"standard", "premium"} else items[:3]
    return {"plan": user.plan, "total": len(items), "locked_count": max(0, len(items) - len(visible)), "items": visible}
