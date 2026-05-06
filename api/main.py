"""FastAPI entrypoint for the mail-handler SaaS shim.

Runs alongside the existing CLI (`main.py`) — the CLI is untouched; this
service exposes the same pipeline multi-tenant over HTTP.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import settings
from api.routers import auth as auth_router
from api.routers import drafts as drafts_router
from api.routers import emails as emails_router
from api.routers import proxy as proxy_router
from api.routers import runs as runs_router
from api.routers import settings as settings_router
from api.routers import sheets as sheets_router
from api.services import scheduler as scheduler_svc

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler_svc.start()
    try:
        yield
    finally:
        scheduler_svc.stop()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Mail Handler API",
        version="0.1.0",
        description="Gmail → LLM → Sheet pipeline, multi-user.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router.router)
    app.include_router(runs_router.router)
    app.include_router(emails_router.router)
    app.include_router(drafts_router.router)
    app.include_router(settings_router.router)
    app.include_router(sheets_router.router)
    app.include_router(proxy_router.router)

    @app.get("/healthz", tags=["meta"])
    def healthz() -> dict[str, object]:
        return {
            "ok": True,
            "app": settings.app_name,
            "env": settings.env,
        }

    @app.get("/", tags=["meta"])
    def root() -> dict[str, str]:
        return {"service": settings.app_name, "docs": "/docs"}

    logger.info("FastAPI app initialized (env=%s)", settings.env)
    return app


app = create_app()
