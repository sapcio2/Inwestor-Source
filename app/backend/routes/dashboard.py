from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, Query

from app.backend.authorization import CurrentIdentity, authenticated_user, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import DashboardCollectionResponse, DashboardPurchasePlanResponse, DashboardRecommendationResponse, DashboardResponse, DashboardStatusResponse

router = APIRouter(
    dependencies=[Depends(authenticated_user)],prefix="/api/v1/dashboard", tags=["Dashboard"])

def _read(api: BackendAPI, identity: CurrentIdentity, force_refresh: bool) -> dict:
    return api.dashboard_snapshot(
        force_refresh=force_refresh,
        user_id=int(identity.user["id"]),
    )

@router.get("", response_model=DashboardResponse, summary="Pobierz pełny snapshot Centrum Dowodzenia", description="Zwraca podsumowanie, ranking, plan zakupów, rekomendację, decyzje, wydarzenia i status.", response_description="Pełny snapshot Centrum Dowodzenia.", operation_id="dashboard.snapshot")
def dashboard(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)], force_refresh: bool = Query(default=False, description="Pomiń cache i ponownie zbuduj snapshot.")) -> DashboardResponse:
    return DashboardResponse(**_read(api, identity, force_refresh))

@router.get("/status", response_model=DashboardStatusResponse, summary="Pobierz status dnia", description="Zwraca sekcję statusu aktualnego snapshotu.", response_description="Status dnia.", operation_id="dashboard.status")
def status(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)], force_refresh: bool = False) -> DashboardStatusResponse:
    data = _read(api, identity, force_refresh)
    return DashboardStatusResponse(status=data["status"], errors=data["errors"])

@router.get("/recommendation", response_model=DashboardRecommendationResponse, summary="Pobierz główną rekomendację dnia", description="Zwraca główną rekomendację Centrum Dowodzenia.", response_description="Rekomendacja dnia.", operation_id="dashboard.recommendation")
def recommendation(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)], force_refresh: bool = False) -> DashboardRecommendationResponse:
    data = _read(api, identity, force_refresh)
    return DashboardRecommendationResponse(recommendation=data["recommendation"], errors=data["errors"])

@router.get("/decisions", response_model=DashboardCollectionResponse, summary="Pobierz decyzje dnia", description="Zwraca listę aktualnych decyzji inwestycyjnych.", response_description="Lista decyzji dnia.", operation_id="dashboard.decisions")
def decisions(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)], force_refresh: bool = False) -> DashboardCollectionResponse:
    data = _read(api, identity, force_refresh)
    items = data["decisions"]
    return DashboardCollectionResponse(total=len(items), items=items, errors=data["errors"])

@router.get("/events", response_model=DashboardCollectionResponse, summary="Pobierz najbliższe wydarzenia", description="Zwraca wydarzenia istotne dla portfela i obserwowanych spółek.", response_description="Lista wydarzeń.", operation_id="dashboard.events")
def events(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)], force_refresh: bool = False) -> DashboardCollectionResponse:
    data = _read(api, identity, force_refresh)
    items = data["events"]
    return DashboardCollectionResponse(total=len(items), items=items, errors=data["errors"])

@router.get("/purchase-plan", response_model=DashboardPurchasePlanResponse, summary="Pobierz plan zakupów", description="Zwraca plan wykorzystania dostępnej gotówki.", response_description="Aktualny plan zakupów.", operation_id="dashboard.purchase_plan")
def purchase_plan(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)], force_refresh: bool = False) -> DashboardPurchasePlanResponse:
    data = _read(api, identity, force_refresh)
    return DashboardPurchasePlanResponse(purchase_plan=data["purchase_plan"], errors=data["errors"])
