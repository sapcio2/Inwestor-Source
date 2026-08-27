from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.internal import InwestorAPI
from app.backend.config import BackendSettings
from app.backend.openapi_metadata import API_DESCRIPTION, OPENAPI_SERVERS, OPENAPI_TAGS, SWAGGER_UI_PARAMETERS
from app.backend.routes.auth import router as auth_router
from app.backend.routes.home_assistant import router as home_assistant_router
from app.backend.routes.first_admin import router as first_admin_router
from app.backend.routes.dashboard import router as dashboard_router
from app.backend.routes.ai_advisor import router as ai_advisor_router
from app.backend.routes.decision_center import router as decision_center_router
from app.backend.routes.health import router as health_router
from app.backend.routes.frontend import router as frontend_router
from app.backend.routes.orders import router as orders_router
from app.backend.routes.transactions import router as transactions_router
from app.backend.routes.portfolio import router as portfolio_router
from app.backend.routes.watchlist import router as watchlist_router
from app.backend.routes.order_book import router as order_book_router
from app.backend.routes.users import router as users_router
from app.backend.routes.websocket import router as websocket_router
from app.backend.routes.profile_backup import router as profile_backup_router
from app.backend.routes.xtb_import import router as xtb_import_router
from app.backend.routes.market_data import router as market_data_router
from app.backend.routes.automation import router as automation_router
from app.backend.routes.market_intelligence import router as market_intelligence_router
from app.backend.routes.fair_value import router as fair_value_router
from app.backend.routes.scanner import router as scanner_router
from app.backend.routes.company_card import router as company_card_router
from app.backend.routes.web_dashboard import router as web_dashboard_router
from app.backend.websocket import WebSocketManager
from app.backend.websocket_publisher import WebSocketEventPublisher
from app.config import ensure_user_directories
from app.database.db import connect, init_schema
from app.core.event_bus import EventBus, event_bus
from app.core.task_queue import task_queue
from app.backend.scheduled_automation import start_scheduled_automation
from app.plugins.registry import register_builtin_plugins

APIFactory = Callable[[], Any]

def initialize_backend_schema() -> None:
    connection = connect()
    try:
        init_schema(connection)
    finally:
        connection.close()

def _runtime_api_factory(api_factory: APIFactory) -> APIFactory:
    if api_factory is InwestorAPI:
        return lambda: InwestorAPI(initialize_schema=False, initialize_ownership=False)
    return api_factory

def create_app(*, settings: BackendSettings | None = None, api_factory: APIFactory = InwestorAPI, initialize_runtime: bool = True, event_bus_instance: EventBus = event_bus) -> FastAPI:
    resolved = settings or BackendSettings.from_environment()
    resolved.validate()

    websocket_manager = WebSocketManager(
        max_connections=resolved.websocket_max_connections,
    )
    websocket_publisher = WebSocketEventPublisher(
        event_bus=event_bus_instance,
        manager=websocket_manager,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if initialize_runtime:
            ensure_user_directories()
            register_builtin_plugins()
            initialize_backend_schema()
            app.state.scheduled_automation = start_scheduled_automation()
        websocket_publisher.start()
        try:
            yield
        finally:
            scheduler = getattr(app.state, "scheduled_automation", None)
            if scheduler is not None:
                scheduler.stop()
            await websocket_publisher.stop()
            await websocket_manager.close_all()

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
    application.state.api_factory = _runtime_api_factory(api_factory) if initialize_runtime else api_factory
    application.state.websocket_manager = websocket_manager
    application.state.websocket_publisher = websocket_publisher
    application.state.task_queue = task_queue
    frontend_dir = Path(__file__).resolve().parents[1] / "frontend"
    application.mount(
        "/static",
        StaticFiles(directory=frontend_dir),
        name="static",
    )
    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(home_assistant_router)
    application.include_router(first_admin_router)
    application.include_router(users_router)
    application.include_router(portfolio_router)
    application.include_router(watchlist_router)
    application.include_router(order_book_router)
    application.include_router(dashboard_router)
    application.include_router(decision_center_router)
    application.include_router(ai_advisor_router)
    application.include_router(web_dashboard_router)
    application.include_router(orders_router)
    application.include_router(transactions_router)
    application.include_router(xtb_import_router)
    application.include_router(market_data_router)
    application.include_router(automation_router)
    application.include_router(market_intelligence_router)
    application.include_router(fair_value_router)
    application.include_router(scanner_router)
    application.include_router(company_card_router)
    application.include_router(profile_backup_router)
    application.include_router(websocket_router)
    application.include_router(frontend_router)
    return application

app = create_app()
