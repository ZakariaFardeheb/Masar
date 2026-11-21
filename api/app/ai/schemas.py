"""Validated output schemas shared by the AI feature modules."""

from __future__ import annotations

from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class ExtractedValue(BaseModel):
    model_config = ConfigDict(extra="ignore")

    value: str | float | int | None = None
    confidence: float = Field(default=0, ge=0, le=1)
    excerpt: str | None = None


class LanguageCertificate(BaseModel):
    name: str
    level: str
    excerpt: str | None = None


class ProfileExtraction(BaseModel):
    model_config = ConfigDict(extra="ignore")

    bac_year: ExtractedValue = Field(default_factory=ExtractedValue)
    bac_stream: ExtractedValue = Field(default_factory=ExtractedValue)
    bac_avg: ExtractedValue = Field(default_factory=ExtractedValue)
    level: ExtractedValue = Field(default_factory=ExtractedValue)
    major: ExtractedValue = Field(default_factory=ExtractedValue)
    institution: ExtractedValue = Field(default_factory=ExtractedValue)
    yearly_avgs: list[dict[str, str | float]] = Field(default_factory=list)
    language_certificates: list[LanguageCertificate] = Field(default_factory=list)


class DocumentExtraction(BaseModel):
    model_config = ConfigDict(extra="ignore")

    doc_type: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    full_name: str | None = None
    birth_date: str | None = Field(default=None, validation_alias=AliasChoices("birth_date", "date_of_birth"))
    expiry_date: str | None = Field(default=None, validation_alias=AliasChoices("expiry_date", "expires_at"))
    number: str | None = None


class ProgramRow(BaseModel):
    model_config = ConfigDict(extra="ignore")

    institution: str | None = None
    country: str | None = None
    city: str | None = None
    title: str | None = None
    level: str | None = None
    language: str | None = None
    min_avg: float | None = None
    required_lang_level: str | None = None
    eligible_streams: list[str] = Field(default_factory=list)
    field_family: str | None = None
    tuition_eur: float | None = None
    application_fee_eur: float | None = None
    deadline: str | None = None
    intake: str | None = None
    source_url: str | None = None


class ProgramRows(BaseModel):
    rows: list[ProgramRow] = Field(default_factory=list)


class Offer(BaseModel):
    model_config = ConfigDict(extra="ignore")

    category: Literal["housing", "insurance"]
    type: str | None = None
    price: float = Field(gt=0)
    period: Literal["month", "year"]
    url: str
    student_suitable: bool
    luxury: bool


class Offers(BaseModel):
    offers: list[Offer] = Field(default_factory=list)


class AdFlag(BaseModel):
    claim: str
    reason: str


class AdScan(BaseModel):
    flags: list[AdFlag] = Field(default_factory=list)


class LetterFeedback(BaseModel):
    dimension: Literal["clarity", "consistency", "specificity", "language"]
    quote: str
    comment: str = Field(max_length=240)
    question: str = Field(max_length=240)


class LetterReview(BaseModel):
    clarity: int = Field(ge=0, le=25)
    consistency: int = Field(ge=0, le=25)
    specificity: int = Field(ge=0, le=25)
    language: int = Field(ge=0, le=25)
    feedback: list[LetterFeedback] = Field(min_length=3, max_length=6)
