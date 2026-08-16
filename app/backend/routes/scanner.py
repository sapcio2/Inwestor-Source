from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, Query, HTTPException

from app.backend.authorization import CurrentIdentity, get_current_identity, investment_writer
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import ScannerProfilesResponse, ScannerResultsResponse, ScannerRunRequest, ScannerRunResponse

router = APIRouter(prefix="/api/v1/scanner", tags=["Scanner"])

@router.get("/profiles", response_model=ScannerProfilesResponse, summary="Pobierz profile skanera",
            description="Zwraca dostępne profile skanowania, liczbę instrumentów i obsługiwane okresy.",
            operation_id="scanner.profiles")
def get_profiles(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)]) -> ScannerProfilesResponse:
    return ScannerProfilesResponse.model_validate(api.scanner_profiles(user_id=int(identity.user["id"])))

@router.get("/results", response_model=ScannerResultsResponse, summary="Pobierz wyniki skanera",
            description="Zwraca zapisany ranking skanera z filtrami rynku, sygnału, oceny i wyszukiwania.",
            operation_id="scanner.results")
def get_results(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)],
                market: str = Query("WSZYSTKIE"), minimum_score: float = Query(0, ge=0, le=100),
                signal: str = Query("WSZYSTKIE"), search: str = Query("")) -> ScannerResultsResponse:
    return ScannerResultsResponse.model_validate(api.scanner_results(market=market, minimum_score=minimum_score, signal=signal, search=search, user_id=int(identity.user["id"])))

@router.post("/run", response_model=ScannerRunResponse, dependencies=[Depends(investment_writer)],
             summary="Uruchom skaner rynku",
             description="Uruchamia istniejący silnik skanera dla wybranego profilu i okresu oraz zapisuje ranking.",
             operation_id="scanner.run")
def run_market_scanner(request: ScannerRunRequest,
                       identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
                       api: Annotated[BackendAPI, Depends(get_backend_api)]) -> ScannerRunResponse:
    try:
        result = api.scanner_run(profile=request.profile, period=request.period, user_id=int(identity.user["id"]))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ScannerRunResponse.model_validate(result)
