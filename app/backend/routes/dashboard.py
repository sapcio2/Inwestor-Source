from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import (
    DashboardCollectionResponse,
    DashboardPurchasePlanResponse,
    DashboardRecommendationResponse,
    DashboardResponse,
    DashboardStatusResponse,
)


router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["dashboard"],
)


def _read(
    api: BackendAPI,
    force_refresh: bool,
) -> dict:
    return api.dashboard_snapshot(
        force_refresh=force_refresh,
    )


@router.get("", response_model=DashboardResponse)
def dashboard(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = Query(default=False),
) -> DashboardResponse:
    return DashboardResponse(
        **_read(api, force_refresh)
    )


@router.get("/status", response_model=DashboardStatusResponse)
def status(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = False,
) -> DashboardStatusResponse:
    data = _read(api, force_refresh)
    return DashboardStatusResponse(
        status=data["status"],
        errors=data["errors"],
    )


@router.get(
    "/recommendation",
    response_model=DashboardRecommendationResponse,
)
def recommendation(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = False,
) -> DashboardRecommendationResponse:
    data = _read(api, force_refresh)
    return DashboardRecommendationResponse(
        recommendation=data["recommendation"],
        errors=data["errors"],
    )


@router.get(
    "/decisions",
    response_model=DashboardCollectionResponse,
)
def decisions(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = False,
) -> DashboardCollectionResponse:
    data = _read(api, force_refresh)
    items = data["decisions"]
    return DashboardCollectionResponse(
        total=len(items),
        items=items,
        errors=data["errors"],
    )


@router.get(
    "/events",
    response_model=DashboardCollectionResponse,
)
def events(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = False,
) -> DashboardCollectionResponse:
    data = _read(api, force_refresh)
    items = data["events"]
    return DashboardCollectionResponse(
        total=len(items),
        items=items,
        errors=data["errors"],
    )


@router.get(
    "/purchase-plan",
    response_model=DashboardPurchasePlanResponse,
)
def purchase_plan(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = False,
) -> DashboardPurchasePlanResponse:
    data = _read(api, force_refresh)
    return DashboardPurchasePlanResponse(
        purchase_plan=data["purchase_plan"],
        errors=data["errors"],
    )
