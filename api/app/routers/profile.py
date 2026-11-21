"""Student-profile reads, manual updates, missing-field questions, and confirmation."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.auth import CurrentUser, get_current_user
from app.db import DatabaseUnavailable
from app.services.profile import (
    ExternalAccountServiceUnavailable,
    ProfileIncomplete,
    ProfileNotFound,
    confirm_profile,
    get_next_question,
    get_profile,
    update_profile,
)


router = APIRouter(prefix="/profile", tags=["profile"])

CEFR = Literal["A1", "A2", "B1", "B2", "C1", "C2"]
StudyLevel = Literal["bac", "L1", "L2", "L3", "M1", "M2"]
TargetLevel = Literal["L1", "L3", "M1", "M2"]
StudyLanguage = Literal["fr", "en", "de", "tr"]


class YearlyAverage(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    year: StudyLevel
    avg: float = Field(ge=0, le=20)


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    bac_year: int | None = Field(default=None, ge=0, le=2027)
    bac_stream: str | None = Field(default=None, max_length=120)
    bac_avg: float | None = Field(default=None, ge=0, le=20)
    level: StudyLevel | None = None
    major: str | None = Field(default=None, max_length=200)
    institution: str | None = Field(default=None, max_length=200)
    yearly_avgs: list[YearlyAverage] | None = None
    lang_fr: CEFR | None = None
    lang_en: CEFR | None = None
    lang_de: CEFR | None = None
    lang_tr: CEFR | None = None
    budget_dzd: int | None = Field(default=None, ge=0)
    has_guarantor: bool | None = None
    target_countries: list[str] | None = None
    target_fields: list[str] | None = None
    study_languages: list[StudyLanguage] | None = None
    target_level: TargetLevel | None = None
    certificates: list[str] | None = None

    @field_validator("bac_stream", "major", "institution", mode="before")
    @classmethod
    def blank_strings_are_missing(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("target_countries")
    @classmethod
    def normalize_country_codes(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        aliases = {
            "FRANCE": "FR", "FRENCH": "FR",
            "ALLEMAGNE": "DE", "GERMANY": "DE",
            "TURQUIE": "TR", "TURKEY": "TR", "TÜRKIYE": "TR",
            "CANADA": "CA", "UNITED STATES": "US", "USA": "US", "ÉTATS-UNIS": "US",
            "UNITED KINGDOM": "GB", "UK": "GB", "ROYAUME-UNI": "GB",
            "SPAIN": "ES", "ESPagne": "ES", "ESPAGNE": "ES",
            "ITALY": "IT", "ITALIE": "IT",
            "PORTUGAL": "PT",
            "BELGIQUE": "BE", "BELGIUM": "BE",
            "SUISSE": "CH", "SWITZERLAND": "CH",
        }
        normalized: list[str] = []
        for item in value:
            raw = item.strip()
            if not raw:
                continue
            upper = raw.upper()
            normalized.append(aliases.get(upper, raw.upper() if len(raw) == 2 and raw.isalpha() else raw))
        if not normalized:
            raise ValueError("At least one country is required")
        return list(dict.fromkeys(normalized))

    @field_validator("target_fields")
    @classmethod
    def clean_target_fields(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return list(dict.fromkeys(field.strip() for field in value if field.strip()))

    @field_validator("study_languages", mode="before")
    @classmethod
    def normalize_study_languages(cls, value: Any) -> Any:
        if isinstance(value, list):
            return [language.lower() if isinstance(language, str) else language for language in value]
        return value


class ProfileFieldResponse(BaseModel):
    field: str
    value: Any = None
    status: Literal["extracted", "to_confirm", "missing", "confirmed"]
    source: Literal["cv", "manual"] | None = None
    confidence: float | None = None
    excerpt: str | None = None


class ProfileResponse(BaseModel):
    profile: dict[str, Any]
    fields: list[ProfileFieldResponse]
    completeness: int = Field(ge=0, le=100)
    missing: list[str]
    confirmed: bool


class ProfileQuestionResponse(BaseModel):
    field: str | None
    question: str | None
    type: str | None
    options: list[Any] | None
    remaining: int = Field(ge=0)


def _db_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={"code": "DATABASE_UNAVAILABLE", "message": "Profile data is temporarily unavailable."},
    )


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "NOT_FOUND", "message": "The account has not been initialized."},
    )


@router.get("", response_model=ProfileResponse)
def read_profile(user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    try:
        return get_profile(user.id)
    except DatabaseUnavailable as exc:
        raise _db_error() from exc


@router.put("", response_model=ProfileResponse)
def save_profile(
    payload: ProfileUpdateRequest,
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "VALIDATION", "message": "At least one profile field is required."},
        )

    try:
        return update_profile(user.id, updates)
    except ProfileNotFound as exc:
        raise _not_found() from exc
    except DatabaseUnavailable as exc:
        raise _db_error() from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "VALIDATION", "message": "No valid profile fields were provided."},
        ) from exc


@router.get("/questions", response_model=ProfileQuestionResponse)
def next_question(
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    language = (accept_language or "fr").split(",", maxsplit=1)[0].split("-", maxsplit=1)[0].strip().lower()
    if language not in {"fr", "ar"}:
        language = "fr"
    try:
        return get_next_question(user.id, language)
    except DatabaseUnavailable as exc:
        raise _db_error() from exc


@router.post("/confirm", response_model=ProfileResponse)
def confirm_student_profile(user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    try:
        return confirm_profile(user.id)
    except ProfileIncomplete as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "PROFILE_NOT_CONFIRMED",
                "message": "Confirm all required profile fields before continuing.",
                "details": {"missing": exc.missing},
            },
        ) from exc
    except ExternalAccountServiceUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "STORAGE_UNAVAILABLE", "message": "The CV could not be safely deleted."},
        ) from exc
    except ProfileNotFound as exc:
        raise _not_found() from exc
    except DatabaseUnavailable as exc:
        raise _db_error() from exc
