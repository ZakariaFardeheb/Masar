"""Account basics, consent records, and account deletion endpoints."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.auth import CurrentUser, get_current_user, get_verified_claims
from app.db import DatabaseUnavailable
from app.services.profile import (
    ExternalAccountServiceUnavailable,
    ProfileConflict,
    ProfileNotFound,
    create_or_update_account,
    delete_account,
    get_account,
    update_account_language,
)


router = APIRouter(tags=["me"])


class MeWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: str = Field(min_length=2, max_length=200)
    date_of_birth: date
    wilaya: str = Field(min_length=1, max_length=100)
    commune: str = Field(min_length=1, max_length=120)
    consents: set[Literal["data_processing", "cv_ai"]]

    @model_validator(mode="after")
    def require_data_consent(self) -> MeWriteRequest:
        if "data_processing" not in self.consents:
            raise ValueError("data_processing consent is required")
        return self


class MeResponse(BaseModel):
    id: str
    role: Literal["student", "admin"]
    plan: Literal["free", "standard", "premium"]
    full_name: str
    email: str
    date_of_birth: date
    wilaya: str
    commune: str
    ui_language: Literal["fr", "ar"]
    consents: list[str]
    completeness: int = Field(ge=0, le=100)


class MeLanguageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ui_language: Literal["fr", "ar"]


def _service_error(exc: DatabaseUnavailable) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={"code": "DATABASE_UNAVAILABLE", "message": "Account data is temporarily unavailable."},
    )


@router.post("/me", response_model=MeResponse, status_code=status.HTTP_201_CREATED)
def save_me(
    payload: MeWriteRequest,
    response: Response,
    claims: dict[str, Any] = Depends(get_verified_claims),
) -> dict[str, Any]:
    user_id = claims["sub"]
    email = claims.get("email")
    if not isinstance(email, str) or "@" not in email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "VALIDATION", "message": "A verified email address is required."},
        )

    try:
        account, created = create_or_update_account(
            user_id,
            email,
            full_name=payload.full_name,
            date_of_birth=payload.date_of_birth,
            wilaya=payload.wilaya,
            commune=payload.commune,
            consents=set(payload.consents),
        )
    except ProfileConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "VALIDATION", "message": "These account details are already in use."},
        ) from exc
    except DatabaseUnavailable as exc:
        raise _service_error(exc) from exc

    if not created:
        response.status_code = status.HTTP_200_OK
    return account


@router.get("/me", response_model=MeResponse)
def read_me(user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    try:
        return get_account(user.id)
    except ProfileNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Complete account setup first."},
        ) from exc
    except DatabaseUnavailable as exc:
        raise _service_error(exc) from exc


@router.put("/me/language", response_model=MeResponse)
def update_me_language(
    payload: MeLanguageRequest,
    user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        update_account_language(user.id, payload.ui_language)
        return get_account(user.id)
    except ProfileNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Complete account setup first."},
        ) from exc
    except DatabaseUnavailable as exc:
        raise _service_error(exc) from exc


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def remove_me(user: CurrentUser = Depends(get_current_user)) -> Response:
    try:
        delete_account(user.id)
    except ExternalAccountServiceUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "ACCOUNT_DELETION_UNAVAILABLE", "message": "Account deletion could not be completed."},
        ) from exc
    except DatabaseUnavailable as exc:
        raise _service_error(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
