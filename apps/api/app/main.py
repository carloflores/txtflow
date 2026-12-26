from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

import app.models  # noqa: F401  (register SQLAlchemy models)
from app import __version__
from app.core.config import settings
from app.core.database import get_db, ping_database
from app.core.errors import AppError, error_payload
from app.core.middleware import SecurityHeadersMiddleware
from app.modules.api_keys.router import router as api_keys_router
from app.modules.auth.router import router as auth_router
from app.modules.auth.schemas import InstanceOut
from app.modules.auth.service import signup_open
from app.modules.devices.device_router import router as device_router
from app.modules.devices.router import router as devices_router
from app.modules.messages.device_router import router as device_messages_router
from app.modules.messages.public_router import router as public_messages_router
from app.modules.messages.router import router as messages_router
from app.modules.plugins.router import router as plugins_router
from app.modules.workspaces.router import router as workspaces_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting %s in %s mode", settings.app_name, settings.environment)
    ping_database()
    yield
    logger.info("Stopping %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        lifespan=lifespan,
        docs_url="/api/docs" if settings.enable_api_docs else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if settings.enable_api_docs else None,
    )

    if settings.trusted_host_list:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_host_list)

    if settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type", "X-CSRF-Token", "X-Workspace-Id"],
        )

    app.add_middleware(SecurityHeadersMiddleware)

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(exc),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # FastAPI's default handler echoes the submitted value (including
        # passwords) in the response. Return field names and safe messages only.
        fields: dict[str, str] = {}
        for error in exc.errors():
            location = ".".join(
                str(part) for part in error.get("loc", ()) if part not in {"body", "query", "path"}
            )
            if location:
                fields.setdefault(location, str(error.get("msg", "Invalid value.")))
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Request validation failed.",
                    "fields": fields,
                }
            },
        )

    app.include_router(auth_router)
    app.include_router(workspaces_router)
    app.include_router(devices_router)
    app.include_router(device_router)
    app.include_router(api_keys_router)
    app.include_router(messages_router)
    app.include_router(plugins_router)
    app.include_router(device_messages_router)
    app.include_router(public_messages_router)

    @app.get("/api/instance", response_model=InstanceOut, tags=["instance"])
    def instance(db: Session = Depends(get_db)) -> InstanceOut:
        return InstanceOut(
            name=settings.app_name,
            version=__version__,
            signup_open=signup_open(db),
        )

    @app.get("/health-check", include_in_schema=False)
    def health_check() -> PlainTextResponse:
        return PlainTextResponse("OK")

    @app.get("/api/health", tags=["health"])
    def health() -> JSONResponse:
        try:
            ping_database()
        except Exception:
            logger.exception("Database health check failed")
            return JSONResponse(status_code=503, content={"status": "degraded"})
        return JSONResponse(content={"status": "ok"})

    @app.get("/", include_in_schema=False)
    def index() -> dict:
        return {
            "name": settings.app_name,
            "docs": "/api/docs" if settings.enable_api_docs else None,
        }

    return app


app = create_app()
