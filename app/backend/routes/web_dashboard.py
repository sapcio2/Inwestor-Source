from __future__ import annotations
from collections import Counter
from typing import Annotated, Any
from fastapi import APIRouter, Depends, Request
from app.backend.authorization import CurrentIdentity, authenticated_user, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import WebDashboardSummaryResponse

router = APIRouter(prefix="/api/v1/dashboard", dependencies=[Depends(authenticated_user)], tags=["Dashboard"])

def _task_summary(records: list[Any]) -> dict[str, Any]:
    statuses = Counter(str(getattr(r, "status", "")).strip().upper() for r in records)
    return {
        "total": len(records),
        "queued": statuses.get("QUEUED", 0),
        "running": statuses.get("RUNNING", 0),
        "success": statuses.get("SUCCESS", 0),
        "failed": statuses.get("FAILED", 0),
        "items": [{
            "task_id": str(getattr(r, "task_id", "")),
            "name": str(getattr(r, "name", "")),
            "status": str(getattr(r, "status", "")),
            "created_at": str(getattr(r, "created_at", "")),
            "started_at": str(getattr(r, "started_at", "")),
            "finished_at": str(getattr(r, "finished_at", "")),
            "error": str(getattr(r, "error", "")),
        } for r in records[:10]],
    }

def _order_summary(report: dict[str, Any]) -> dict[str, Any]:
    items = list(report.get("items", []))
    statuses = Counter(str(i.get("status", "")).strip().upper() for i in items)
    return {
        "total": int(report.get("total", len(items))),
        "active": int(report.get("active_count", statuses.get("ACTIVE", 0))),
        "executed": statuses.get("EXECUTED", 0),
        "cancelled": statuses.get("CANCELLED", 0),
        "reserved_total": float(report.get("reserved_total", 0.0)),
        "items": items[:10],
    }

@router.get(
    "/summary",
    response_model=WebDashboardSummaryResponse,
    summary="Pobierz podsumowanie Web Dashboard",
    description="Agreguje stan backendu, liczbę połączeń WebSocket, ostatnie zadania i statystyki zleceń.",
    response_description="Podsumowanie dla strony głównej Inwestora 5.0.",
    operation_id="dashboard.web_summary",
)
async def web_dashboard_summary(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    request: Request,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> WebDashboardSummaryResponse:
    health = api.health()
    orders = api.order_list(user_id=int(identity.user["id"]))
    records = request.app.state.task_queue.list_records(limit=25)
    manager = request.app.state.websocket_manager
    connections = await manager.connection_count()
    return WebDashboardSummaryResponse(
        backend={
            "status": "healthy",
            "service": "inwestor-backend",
            "database": str(health.get("database", "UNKNOWN")),
            "schema_version": int(health.get("schema_version", 0)),
            "plugins": int(health.get("plugins", 0)),
        },
        websocket={
            "connections": int(connections),
            "limit": int(manager.max_connections),
        },
        tasks=_task_summary(records),
        orders=_order_summary(orders),
    )
