from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.backend.ai_advisor import build_ai_advisor_response
from app.backend.authorization import authenticated_user
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import AIAdvisorResponse


router = APIRouter(
    prefix="/api/v1/ai-advisor",
    dependencies=[Depends(authenticated_user)],
    tags=["AI Advisor"],
)


@router.get(
    "",
    response_model=AIAdvisorResponse,
    summary="Pobierz raport Portfolio AI Advisor",
    description=(
        "Zwraca najważniejszą decyzję, najlepszą okazję, "
        "największe ryzyko, uporządkowane rekomendacje oraz "
        "kontekst Portfolio Health. Endpoint jest przeznaczony "
        "dla osobnego modułu webowego AI Advisor."
    ),
    response_description="Aktualny raport Portfolio AI Advisor.",
    operation_id="ai_advisor.report",
)
def get_ai_advisor(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = Query(
        default=False,
        description="Pomiń cache Dashboard Intelligence.",
    ),
) -> AIAdvisorResponse:
    snapshot = api.dashboard_snapshot(
        force_refresh=force_refresh,
    )
    return AIAdvisorResponse.model_validate(
        build_ai_advisor_response(snapshot)
    )
