from __future__ import annotations
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from app.backend.authorization import investment_writer
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import FundamentalListResponse, FundamentalRefreshResponse, MarketIntelligenceStatusResponse, MarketIntelligenceUniverseCreateRequest, MarketIntelligenceUniverseUpdateRequest, MarketIntelligenceUniverseItemResponse, MarketIntelligenceUniverseListResponse, MarketIntelligenceUniverseImportRequest, MarketIntelligenceUniverseImportResponse, MarketIntelligenceUniverseGroupsResponse, FinancialStatementListResponse, FinancialStatementsStatusResponse, FinancialStatementImportOneResponse, FinancialStatementImportBatchResponse, FinancialStatementCoverageBatchResponse, FinancialStatementSyncHistoryResponse, FinancialStatementImportStatusResponse, FinancialRatioLatestResponse, FinancialRatioHistoryResponse, FinancialGrowthSummaryResponse, FinancialGrowthUniverseResponse, FinancialGrowthHistoryResponse, FinancialHealthSnapshotResponse, CompositeRatingResponse, CompositeRatingRankingResponse, CompositeRatingPriorityResponse
router=APIRouter(prefix="/api/v1/market-intelligence", tags=["Market Intelligence"])

@router.get("/status", response_model=MarketIntelligenceStatusResponse, summary="Pobierz stan Market Intelligence", description="Zwraca stan cache danych fundamentalnych i informacje o dostawcy.", operation_id="market_intelligence.status")
def status(api: Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_status()

@router.get("/fundamentals", response_model=FundamentalListResponse, summary="Pobierz dane fundamentalne", description="Zwraca zapisane dane fundamentalne wraz z oceną kompletności.", operation_id="market_intelligence.fundamentals.list")
def fundamentals(api: Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_fundamentals()

@router.post("/fundamentals/{market}/{ticker}/refresh", response_model=FundamentalRefreshResponse, dependencies=[Depends(investment_writer)], summary="Aktualizuj fundamenty instrumentu", description="Pobiera najnowsze dane fundamentalne wybranego instrumentu i zapisuje je w cache.", operation_id="market_intelligence.fundamentals.refresh_one")
def refresh_one(market:str,ticker:str,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try: return api.market_intelligence_refresh_one(market=market,ticker=ticker)
    except ValueError as exc: raise HTTPException(status_code=404,detail=str(exc)) from exc

@router.post("/fundamentals/refresh", response_model=FundamentalRefreshResponse, dependencies=[Depends(investment_writer)], summary="Aktualizuj wszystkie fundamenty", description="Pobiera dane fundamentalne wszystkich instrumentów i zapisuje wynik w cache.", operation_id="market_intelligence.fundamentals.refresh_all")
def refresh_all(api:Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_refresh_all()


@router.get("/universe/groups", response_model=MarketIntelligenceUniverseGroupsResponse, summary="Pobierz grupy do importu", description="Zwraca dostępne grupy watchlisty.", operation_id="market_intelligence.universe.groups")
def universe_groups(api:Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_universe_groups()

@router.get("/universe", response_model=MarketIntelligenceUniverseListResponse, summary="Pobierz universum Market Intelligence", description="Zwraca instrumenty zarządzane niezależnie od portfela i watchlisty.", operation_id="market_intelligence.universe.list")
def universe_list(api:Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_universe()

@router.post("/universe", response_model=MarketIntelligenceUniverseItemResponse, dependencies=[Depends(investment_writer)], summary="Dodaj instrument do universum", description="Dodaje lub ponownie aktywuje instrument Market Intelligence.", operation_id="market_intelligence.universe.create")
def universe_create(payload:MarketIntelligenceUniverseCreateRequest,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try: return api.market_intelligence_universe_add(**payload.model_dump())
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.patch("/universe/{item_id}", response_model=MarketIntelligenceUniverseItemResponse, dependencies=[Depends(investment_writer)], summary="Zmień instrument universum", description="Aktualizuje nazwę, ticker dostawcy, aktywność lub oznaczenie ulubione.", operation_id="market_intelligence.universe.update")
def universe_update(item_id:int,payload:MarketIntelligenceUniverseUpdateRequest,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try: return api.market_intelligence_universe_update(item_id,**payload.model_dump(exclude_none=True))
    except LookupError as exc: raise HTTPException(status_code=404,detail=str(exc)) from exc

@router.delete("/universe/{item_id}", dependencies=[Depends(investment_writer)], summary="Usuń instrument z universum", description="Usuwa wyłącznie wpis Market Intelligence, bez zmian w portfelu i watchliście.", operation_id="market_intelligence.universe.delete")
def universe_delete(item_id:int,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try: return api.market_intelligence_universe_delete(item_id)
    except LookupError as exc: raise HTTPException(status_code=404,detail=str(exc)) from exc

@router.post("/universe/import", response_model=MarketIntelligenceUniverseImportResponse, dependencies=[Depends(investment_writer)], summary="Importuj instrumenty do universum", description="Obsługuje podgląd i import z portfela, watchlisty, skanera lub grupy.", operation_id="market_intelligence.universe.import")
def universe_import(payload:MarketIntelligenceUniverseImportRequest,api:Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_universe_import(**payload.model_dump())



@router.get(
    "/financial-statements/status",
    response_model=FinancialStatementsStatusResponse,
    summary="Pobierz stan sprawozdań finansowych",
    description="Zwraca liczbę zapisanych raportów rocznych i kwartalnych oraz datę najnowszego raportu.",
    operation_id="market_intelligence.financial_statements.status",
)
def financial_statements_status_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    return api.financial_statements_status()


@router.get(
    "/financial-statements",
    response_model=FinancialStatementListResponse,
    summary="Pobierz sprawozdania finansowe",
    description="Zwraca historię rocznych i kwartalnych sprawozdań finansowych z lokalnego cache.",
    operation_id="market_intelligence.financial_statements.list",
)
def financial_statements_list_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    market: str = "",
    ticker: str = "",
    period_type: str = "",
    limit: int = 250,
):
    try:
        return api.financial_statements_list(
            market=market,
            ticker=ticker,
            period_type=period_type,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc



@router.get(
    "/financial-statements/import/status",
    response_model=FinancialStatementImportStatusResponse,
    summary="Pobierz status importu sprawozdań",
    description="Zwraca wynik ostatniej synchronizacji sprawozdań oraz liczbę poprawnych i nieudanych synchronizacji.",
    operation_id="market_intelligence.financial_statements.import_status",
)
def financial_statements_import_status_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    return api.financial_statements_import_status()


@router.get(
    "/financial-statements/import/history",
    response_model=FinancialStatementSyncHistoryResponse,
    summary="Pobierz historię synchronizacji sprawozdań",
    description="Zwraca historię prób importu sprawozdań wraz z providerem, liczbą pobranych i zapisanych raportów oraz błędami.",
    operation_id="market_intelligence.financial_statements.import_history",
)
def financial_statements_import_history_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    limit: int = 100,
):
    return api.financial_statements_sync_history(limit=limit)


@router.post(
    "/financial-statements/import/{market}/{ticker}",
    response_model=FinancialStatementImportOneResponse,
    summary="Zaimportuj sprawozdania dla jednej spółki",
    description="Uruchamia import sprawozdań dla wskazanego rynku i tickera przy użyciu skonfigurowanego providera.",
    operation_id="market_intelligence.financial_statements.import_one",
)
def financial_statements_import_one_endpoint(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    return api.financial_statements_import_one(market=market, ticker=ticker)


@router.post(
    "/financial-statements/import-universe",
    response_model=FinancialStatementImportBatchResponse,
    summary="Zaimportuj sprawozdania całego aktywnego universum",
    description="Uruchamia import dla wszystkich aktywnych pozycji Market Intelligence Universe i zwraca zbiorcze wyniki.",
    operation_id="market_intelligence.financial_statements.import_universe",
)
def financial_statements_import_universe_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    return api.financial_statements_import_universe()



@router.post(
    "/financial-statements/import-coverage",
    response_model=FinancialStatementCoverageBatchResponse,
    dependencies=[Depends(investment_writer)],
    summary="Uzupełnij Financial Statements dla Composite Rating",
    description=(
        "Importuje brakujące Financial Statements dla wybranego rynku w ograniczonym "
        "batchu. Pomija instrumenty z wystarczającą historią roczną i zwraca liczbę "
        "pozostałych kandydatów do kolejnego batcha."
    ),
    operation_id="market_intelligence.financial_statements.import_coverage",
)
def financial_statements_import_coverage_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    market: str = Query(default=""),
    limit: int = Query(default=25, ge=1, le=100),
    min_annual_reports: int = Query(default=2, ge=1, le=10),
    skip_recent_hours: int = Query(default=24, ge=0, le=720),
):
    return api.financial_statements_import_coverage(
        market=market,
        limit=limit,
        min_annual_reports=min_annual_reports,
        skip_recent_hours=skip_recent_hours,
    )



@router.get(
    "/financial-ratios/{market}/{ticker}/latest",
    response_model=FinancialRatioLatestResponse,
    summary="Pobierz najnowsze wskaźniki finansowe spółki",
    description="Liczy wskaźniki finansowe z najnowszego dostępnego sprawozdania rocznego lub kwartalnego.",
    operation_id="market_intelligence.financial_ratios.latest",
)
def financial_ratios_latest_endpoint(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    period_type: str = "ANNUAL",
):
    try:
        return api.financial_ratios_latest(
            market=market,
            ticker=ticker,
            period_type=period_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/financial-ratios/{market}/{ticker}/history",
    response_model=FinancialRatioHistoryResponse,
    summary="Pobierz historię wskaźników finansowych spółki",
    description="Zwraca historię rentowności, marż, zadłużenia, płynności i efektywności dla kolejnych raportów.",
    operation_id="market_intelligence.financial_ratios.history",
)
def financial_ratios_history_endpoint(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    period_type: str = "",
    limit: int = 40,
):
    try:
        return api.financial_ratios_history(
            market=market,
            ticker=ticker,
            period_type=period_type,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/financial-ratios/universe",
    response_model=FinancialRatioHistoryResponse,
    summary="Pobierz najnowsze wskaźniki aktywnego universum",
    description="Zwraca najnowsze dostępne wskaźniki dla aktywnych instrumentów Market Intelligence Universe.",
    operation_id="market_intelligence.financial_ratios.universe",
)
def financial_ratios_universe_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    period_type: str = "ANNUAL",
):
    try:
        return api.financial_ratios_universe(period_type=period_type)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc



@router.get(
    "/financial-growth/{market}/{ticker}/summary",
    response_model=FinancialGrowthSummaryResponse,
    summary="Pobierz analizę wzrostu spółki",
    description="Liczy YoY, CAGR 3/5 lat, trend oraz serię kolejnych okresów wzrostu dla kluczowych danych finansowych.",
    operation_id="market_intelligence.financial_growth.summary",
)
def financial_growth_summary_endpoint(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    period_type: str = "ANNUAL",
):
    try:
        return api.financial_growth_summary(
            market=market,
            ticker=ticker,
            period_type=period_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/financial-growth/{market}/{ticker}/history",
    response_model=FinancialGrowthHistoryResponse,
    summary="Pobierz historię wzrostu wybranej miary",
    description="Zwraca wartości historyczne oraz dynamikę YoY dla wybranej miary: przychodów, EPS, zysku netto, FCF, EBIT lub EBITDA.",
    operation_id="market_intelligence.financial_growth.history",
)
def financial_growth_history_endpoint(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    metric: str = "revenue",
    period_type: str = "ANNUAL",
    limit: int = 20,
):
    try:
        return api.financial_growth_history(
            market=market,
            ticker=ticker,
            metric=metric,
            period_type=period_type,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/financial-growth/universe",
    response_model=FinancialGrowthUniverseResponse,
    summary="Pobierz analizę wzrostu aktywnego universum",
    description="Zwraca analizę wzrostu dla aktywnych instrumentów Market Intelligence Universe posiadających historię sprawozdań.",
    operation_id="market_intelligence.financial_growth.universe",
)
def financial_growth_universe_endpoint(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    period_type: str = "ANNUAL",
):
    try:
        return api.financial_growth_universe(period_type=period_type)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.get(
    "/financial-health/{market}/{ticker}",
    response_model=FinancialHealthSnapshotResponse,
    summary="Pobierz Financial Health instrumentu",
    description=(
        "Zwraca zintegrowany Financial Health Score, confidence, explainability "
        "oraz flagi ryzyka dla wybranego instrumentu."
    ),
    operation_id="market_intelligence.financial_health.get",
)
def financial_health(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    try:
        return api.market_intelligence_financial_health(
            market=market,
            ticker=ticker,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc




@router.get(
    "/composite-rating/ranking",
    response_model=CompositeRatingRankingResponse,
    summary="Ranking Composite Rating universe",
    description="Liczy Composite Rating aktywnych instrumentów Market Intelligence i zwraca ranking.",
    operation_id="market_intelligence.composite_rating.ranking",
)
def composite_rating_ranking_endpoint(
    market: str = "",
    limit: int = 100,
    min_coverage_pct: float = 0.0,
    api: Annotated[BackendAPI, Depends(get_backend_api)] = None,
) -> CompositeRatingRankingResponse:
    return CompositeRatingRankingResponse.model_validate(
        api.market_intelligence_composite_rating_ranking(
            market=market,
            limit=limit,
            min_coverage_pct=min_coverage_pct,
        )
    )

@router.get(
    "/composite-rating/{market}/{ticker}",
    response_model=CompositeRatingResponse,
    summary="Pobierz Composite Rating instrumentu",
    description=(
        "Łączy wycenę, Financial Health, wzrost i jakość finansową "
        "w jeden Composite Investment Score 0–100."
    ),
    response_description="Composite Rating wybranego instrumentu.",
    operation_id="market_intelligence.composite_rating.get",
)
def composite_rating_endpoint(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> CompositeRatingResponse:
    try:
        return CompositeRatingResponse.model_validate(
            api.market_intelligence_composite_rating(
                market=market,
                ticker=ticker,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.get(
    "/composite-rating/priorities",
    response_model=CompositeRatingPriorityResponse,
    summary="Priorytety Composite Rating",
    description="Klasyfikuje ranking Composite Rating jako TOP PICK, WATCH, WAIT lub AVOID.",
    operation_id="market_intelligence.composite_rating.priorities",
)
def composite_rating_priorities_endpoint(
    market: str = "",
    limit: int = 100,
    min_coverage_pct: float = 0.0,
    api: Annotated[BackendAPI, Depends(get_backend_api)] = None,
) -> CompositeRatingPriorityResponse:
    return CompositeRatingPriorityResponse.model_validate(
        api.composite_rating_priorities(market=market, limit=limit, min_coverage_pct=min_coverage_pct)
    )
