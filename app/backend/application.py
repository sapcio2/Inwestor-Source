from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from app.api.internal import InwestorAPI
from app.backend.config import BackendSettings
from app.backend.routes.dashboard import router as dashboard_router
from app.backend.routes.health import router as health_router
from app.backend.routes.orders import router as orders_router
from app.backend.routes.portfolio import router as portfolio_router
from app.backend.routes.watchlist import router as watchlist_router
from app.config import ensure_user_directories
from app.plugins.registry import register_builtin_plugins


APIFactory = Callable[[], Any]


def create_app(
    *,
    settings: BackendSettings | None = None,
    api_factory: APIFactory = InwestorAPI,
    initialize_runtime: bool = True,
) -> FastAPI:
    resolved = settings or BackendSettings.from_environment()
    resolved.validate()

    @asynccontextmanager
    async def lifespan(
        app: FastAPI,
    ) -> AsyncIterator[None]:
        if initialize_runtime:
            ensure_user_directories()
            register_builtin_plugins()
        yield

    application = FastAPI(
        title=resolved.api_title,
        version=resolved.api_version,
        description=(
            "Backend webowy Inwestora 5.0. "
            "Warstwa HTTP korzysta z istniejących "
            "serwisów domenowych Inwestora 4.0."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    application.state.settings = resolved
    application.state.api_factory = api_factory
    application.include_router(health_router)
    application.include_router(portfolio_router)
    application.include_router(watchlist_router)
    application.include_router(dashboard_router)
    application.include_router(orders_router)
    return application


app = create_app()
