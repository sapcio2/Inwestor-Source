from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from app.api.internal import InwestorAPI
from app.backend.config import BackendSettings
from app.backend.openapi_metadata import API_DESCRIPTION, OPENAPI_SERVERS, OPENAPI_TAGS, SWAGGER_UI_PARAMETERS
from app.backend.routes.auth import router as auth_router
from app.backend.routes.dashboard import router as dashboard_router
from app.backend.routes.health import router as health_router
from app.backend.routes.orders import router as orders_router
from app.backend.routes.portfolio import router as portfolio_router
from app.backend.routes.watchlist import router as watchlist_router
from app.backend.routes.users import router as users_router
from app.config import ensure_user_directories
from app.plugins.registry import register_builtin_plugins

APIFactory = Callable[[], Any]

def create_app(*, settings: BackendSettings | None = None, api_factory: APIFactory = InwestorAPI, initialize_runtime: bool = True) -> FastAPI:
    resolved = settings or BackendSettings.from_environment()
    resolved.validate()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if initialize_runtime:
            ensure_user_directories()
            register_builtin_plugins()
        yield

    application = FastAPI(
        title=resolved.api_title,
        version=resolved.api_version,
        description=API_DESCRIPTION,
        contact={"name": "Inwestor Project"},
        license_info={"name": "Proprietary"},
        openapi_tags=OPENAPI_TAGS,
        servers=OPENAPI_SERVERS,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
        lifespan=lifespan,
    )
    application.state.settings = resolved
    application.state.api_factory = api_factory
    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(users_router)
    application.include_router(portfolio_router)
    application.include_router(watchlist_router)
    application.include_router(dashboard_router)
    application.include_router(orders_router)
    return application

app = create_app()
