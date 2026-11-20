"""Supabase access-token verification and application role dependencies."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Callable
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError, PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError

from app.config import get_setting
from app.db import DatabaseUnavailable, get_user_access


bearer_scheme = HTTPBearer(auto_error=False)
_ASYMMETRIC_ALGORITHMS = {"ES256", "RS256"}


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str | None
    role: str = "student"
    plan: str = "free"


@lru_cache(maxsize=1)
def _jwks_client() -> PyJWKClient:
    project_url = get_setting("SUPABASE_URL")
    if not project_url:
        raise RuntimeError("SUPABASE_URL is not configured")
    issuer = f"{project_url.rstrip('/')}/auth/v1"
    return PyJWKClient(f"{issuer}/.well-known/jwks.json", cache_jwk_set=True, lifespan=300)


def _verify_token(token: str) -> dict[str, Any]:
    project_url = get_setting("SUPABASE_URL")
    if not project_url:
        raise RuntimeError("SUPABASE_URL is not configured")

    issuer = f"{project_url.rstrip('/')}/auth/v1"
    header = jwt.get_unverified_header(token)
    algorithm = header.get("alg")

    options = {"require": ["exp", "iss", "sub", "aud"]}
    if algorithm == "HS256":
        secret = get_setting("SUPABASE_JWT_SECRET")
        if not secret:
            raise RuntimeError("HS256 token received but SUPABASE_JWT_SECRET is not configured")
        key: Any = secret
        algorithms = ["HS256"]
    elif algorithm in _ASYMMETRIC_ALGORITHMS:
        key = _jwks_client().get_signing_key_from_jwt(token).key
        algorithms = [algorithm]
    else:
        raise InvalidTokenError("Unsupported Supabase signing algorithm")

    claims = jwt.decode(
        token,
        key,
        algorithms=algorithms,
        audience="authenticated",
        issuer=issuer,
        options=options,
    )
    if not isinstance(claims.get("sub"), str):
        raise InvalidTokenError("Token subject is missing")
    try:
        claims["sub"] = str(UUID(claims["sub"]))
    except ValueError as exc:
        raise InvalidTokenError("Token subject is not a valid user id") from exc
    return claims


async def get_verified_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHENTICATED", "message": "A bearer access token is required."},
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return await asyncio.to_thread(_verify_token, credentials.credentials)
    except (PyJWKClientConnectionError, RuntimeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "AUTH_UNAVAILABLE", "message": "Authentication verification is unavailable."},
        ) from exc
    except (InvalidTokenError, PyJWKClientError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHENTICATED", "message": "The access token is invalid or expired."},
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


async def get_current_user(claims: dict[str, Any] = Depends(get_verified_claims)) -> CurrentUser:
    """Resolve application role and plan from ``users``; new users default to student/free."""
    user_id = claims["sub"]
    try:
        access = await asyncio.to_thread(get_user_access, user_id)
    except DatabaseUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "DATABASE_UNAVAILABLE", "message": "User access could not be verified."},
        ) from exc

    return CurrentUser(
        id=user_id,
        email=claims.get("email"),
        role=access["role"] if access else "student",
        plan=access["plan"] if access else "free",
    )


async def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser | None:
    """Verify a bearer token when supplied; useful for cron endpoints with a demo admin path."""
    if credentials is None:
        return None
    claims = await get_verified_claims(credentials)
    return await get_current_user(claims)


def require_roles(*allowed_roles: str) -> Callable[..., Any]:
    """FastAPI dependency that restricts a route to roles stored in the users table."""

    async def role_dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "You do not have access to this resource."},
            )
        return user

    return role_dependency


def require_plans(*allowed_plans: str) -> Callable[..., Any]:
    """Enforce subscription access in the API, independent of frontend controls."""

    async def plan_dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.plan not in allowed_plans:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "PLAN_REQUIRED",
                    "message": "This feature requires a paid plan.",
                    "details": {"required_plan": allowed_plans[0]},
                },
            )
        return user

    return plan_dependency
