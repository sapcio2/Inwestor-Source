from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.backend.authorization import CurrentIdentity, authenticated_user, get_current_identity
from app.backend.attention_engine import build_attention_brief
from app.backend.decision_center import (
    build_decision_center_response,
    find_decision,
)
from app.backend.dependencies import BackendAPI, get_backend_api
from app.services.historical_decision_context import build_historical_decision_context
from app.services.historical_decision_alignment import build_historical_decision_alignment
from app.backend.schemas import (
    AttentionBriefResponse,
    DecisionCenterItemResponse,
    DecisionCenterResponse,
    CompositeActionQueueResponse,
    CompositeDecisionDetailsResponse,
    DecisionHistoryTimelineResponse,
    DecisionRecheckRecordRequest,
    DecisionRecheckHistoryItemResponse,
)


router = APIRouter(
    prefix="/api/v1/decision-center",
    dependencies=[Depends(authenticated_user)],
    tags=["AI Decision Center"],
)


@router.get(
    "",
    response_model=DecisionCenterResponse,
    summary="Pobierz AI Decision Center",
    description=(
        "Zwraca stabilny ranking decyzji, rekomendację dnia, "
        "priorytet portfela, poziomy pewności, ryzyko oraz "
        "czynniki wyjaśniające. Dane pochodzą z istniejącego "
        "silnika Centrum Dowodzenia."
    ),
    response_description="Aktualny snapshot AI Decision Center.",
    operation_id="decision_center.list",
)
def get_decision_center(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = Query(
        default=False,
        description="Pomiń cache Centrum Dowodzenia.",
    ),
) -> DecisionCenterResponse:
    snapshot = api.dashboard_snapshot(
        force_refresh=force_refresh,
        user_id=int(identity.user["id"]),
    )
    return DecisionCenterResponse.model_validate(
        build_decision_center_response(snapshot)
    )


@router.get(
    "/attention",
    response_model=AttentionBriefResponse,
    summary="Pobierz Attention Brief",
    description=(
        "Agreguje istniejące sygnały Decision Center, Portfolio Health i "
        "Composite Action Queue do krótkiej listy spraw wymagających uwagi. "
        "Endpoint nie uruchamia nowych analiz, nie zapisuje stanu i nie składa zleceń."
    ),
    response_description="Krótka lista spraw wymagających uwagi.",
    operation_id="decision_center.attention",
)
def get_attention_brief(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    limit: int = Query(default=5, ge=1, le=10),
) -> AttentionBriefResponse:
    snapshot = api.dashboard_snapshot(
        force_refresh=False,
        user_id=int(identity.user["id"]),
    )
    decision_center = build_decision_center_response(snapshot)
    composite_queue = api.composite_rating_action_queue(
        market="",
        limit=15,
        min_coverage_pct=75.0,
        include_avoid=False,
    )
    return AttentionBriefResponse.model_validate(
        build_attention_brief(
            decision_center,
            composite_queue,
            limit=limit,
        )
    )


@router.get(
    "/composite-actions",
    response_model=CompositeActionQueueResponse,
    summary="Pobierz Composite Rating Action Queue",
    description=(
        "Zwraca kolejkę instrumentów do analizy: ANALYZE NOW, REVIEW, MONITOR "
        "oraz opcjonalnie SKIP. Endpoint nie składa ani nie modyfikuje zleceń."
    ),
    response_description="Kolejka analityczna Composite Rating.",
    operation_id="decision_center.composite_actions",
)
def get_composite_action_queue(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    market: str = Query(default=""),
    limit: int = Query(default=15, ge=1, le=100),
    min_coverage_pct: float = Query(default=75.0, ge=0.0, le=100.0),
    include_avoid: bool = Query(default=False),
) -> CompositeActionQueueResponse:
    return CompositeActionQueueResponse.model_validate(
        api.composite_rating_action_queue(
            market=market,
            limit=limit,
            min_coverage_pct=min_coverage_pct,
            include_avoid=include_avoid,
        )
    )


@router.get(
    "/composite-actions/{market}/{ticker}",
    response_model=CompositeDecisionDetailsResponse,
    summary="Pobierz szczegóły decyzji Composite Rating",
    description=(
        "Zwraca pełny pakiet decyzyjny instrumentu: score, cztery filary, "
        "mocne i słabe strony, follow-up oraz uzasadnienie priorytetu. "
        "Endpoint nie składa ani nie wykonuje zleceń."
    ),
    response_description="Szczegóły decyzji Composite Rating.",
    operation_id="decision_center.composite_action_details",
)
def get_composite_action_details(
    market: str,
    ticker: str,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> CompositeDecisionDetailsResponse:
    details = api.composite_rating_decision_details(
        market=market,
        ticker=ticker,
        user_id=int(identity.user["id"]),
    )
    payload = dict(details)
    connection = getattr(api, "connection", None)
    if connection is not None:
        historical_context = build_historical_decision_context(
            connection,
            market=market,
            ticker=ticker,
            horizon_months=12,
        )
        historical_context = dict(historical_context)
        historical_context["decision_alignment"] = (
            build_historical_decision_alignment(
                payload,
                historical_context,
            )
        )
        payload["historical_context"] = historical_context
    return CompositeDecisionDetailsResponse.model_validate(payload)

@router.get(
    "/composite-actions/{market}/{ticker}/history",
    response_model=DecisionHistoryTimelineResponse,
    summary="Pobierz timeline historii decyzji Composite Rating",
    description=(
        "Zwraca zapisane snapshoty decyzji od najnowszego oraz zmiany względem "
        "poprzedniego stanu. Endpoint jest tylko do odczytu i nie składa zleceń."
    ),
    response_description="Timeline historii decyzji Composite Rating.",
    operation_id="decision_center.composite_action_history",
)
def get_composite_action_history(
    market: str,
    ticker: str,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    limit: int = Query(default=20, ge=1, le=100),
) -> DecisionHistoryTimelineResponse:
    return DecisionHistoryTimelineResponse.model_validate(
        api.composite_rating_decision_history(market=market,ticker=ticker,limit=limit,user_id=int(identity.user["id"]))
    )


@router.post(
    "/composite-actions/{market}/{ticker}/rechecks",
    response_model=DecisionRecheckHistoryItemResponse,
    summary="Zapisz wynik ręcznej ponownej oceny decyzji",
    description=(
        "Zapisuje wynik rechecku wykonanego po jawnej akcji odświeżenia użytkownika. "
        "Nie wykonuje odświeżenia, nie zmienia decyzji i nie składa zleceń."
    ),
    response_description="Zapisany wynik rechecku decyzji.",
    operation_id="decision_center.composite_action_recheck_record",
)
def record_composite_action_recheck(
    market: str,
    ticker: str,
    body: DecisionRecheckRecordRequest,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> DecisionRecheckHistoryItemResponse:
    return DecisionRecheckHistoryItemResponse.model_validate(
        api.composite_rating_decision_recheck_record(market=market,ticker=ticker,payload=body.model_dump(),user_id=int(identity.user["id"]))
    )


@router.get(
    "/{ticker}",
    response_model=DecisionCenterItemResponse,
    summary="Pobierz decyzję dla instrumentu",
    description=(
        "Zwraca szczegóły znormalizowanej decyzji AI dla "
        "wskazanego tickera."
    ),
    response_description="Szczegóły decyzji AI.",
    operation_id="decision_center.item",
)
def get_decision_center_item(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    force_refresh: bool = Query(default=False),
) -> DecisionCenterItemResponse:
    snapshot = api.dashboard_snapshot(
        force_refresh=force_refresh,
        user_id=int(identity.user["id"]),
    )
    response = build_decision_center_response(snapshot)
    item = find_decision(response, ticker)

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Nie znaleziono decyzji dla wskazanego tickera.",
        )

    return DecisionCenterItemResponse.model_validate(item)


