"""FastAPI application entry point."""

import sys
from pathlib import Path

# Allow both supported launches: `cd api && uvicorn app.main:app` and
# `cd api/app && uvicorn main:app`.
_API_ROOT = str(Path(__file__).resolve().parents[1])
if _API_ROOT not in sys.path:
    sys.path.insert(0, _API_ROOT)

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_setting
from app.routers.admin import router as admin_router
from app.routers.agencies import router as agencies_router
from app.routers.applications import router as applications_router
from app.routers.documents import router as documents_router
from app.routers.health import router as health_router
from app.routers.internal import router as internal_router
from app.routers.letters import router as letters_router
from app.routers.matches import router as matches_router
from app.routers.me import router as me_router
from app.routers.profile import router as profile_router
from app.routers.profile_cv import router as profile_cv_router
from app.routers.plans import router as plans_router
from app.routers.programs import router as programs_router


app = FastAPI(
    title="Masar Barra API",
    description="API for student guidance, programme matching, and application preparation.",
    version="0.1.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url=None,
)

cors_origins = [origin.strip() for origin in (get_setting("CORS_ORIGINS", "http://localhost:3000") or "").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept-Language", "X-Cron-Secret"],
)


@app.exception_handler(HTTPException)
async def http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail:
        error = {
            "code": detail["code"],
            "message": detail.get("message", "Request failed."),
            "details": detail.get("details", {}),
        }
    else:
        code_by_status = {401: "UNAUTHENTICATED", 403: "FORBIDDEN", 404: "NOT_FOUND"}
        error = {
            "code": code_by_status.get(exc.status_code, "REQUEST_FAILED"),
            "message": str(detail),
            "details": {},
        }
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": error},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": "VALIDATION",
                "message": "The request is invalid.",
                "details": jsonable_encoder(exc.errors()),
            }
        },
    )


api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(me_router)
api_router.include_router(profile_router)
api_router.include_router(profile_cv_router)
api_router.include_router(matches_router)
api_router.include_router(programs_router)
api_router.include_router(documents_router)
api_router.include_router(applications_router)
api_router.include_router(internal_router)
api_router.include_router(letters_router)
api_router.include_router(agencies_router)
api_router.include_router(plans_router)
api_router.include_router(admin_router)
app.include_router(api_router)


@app.get("/health", tags=["system"], include_in_schema=False)
def railway_health() -> dict[str, str]:
    return {"status": "ok"}
