from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core import settings
from app.db.init_db import create_all
from app.db.session import engine
from app.routers import ingest, insights, transactions


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # tighten for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    async def _startup() -> None:
        if settings.db_auto_create:
            await create_all(engine)

    app.include_router(ingest.router)
    app.include_router(transactions.router)
    app.include_router(insights.router)

    @app.get("/health")
    async def health():
        return {"status": "ok", "env": settings.environment}

    return app


app = create_app()

