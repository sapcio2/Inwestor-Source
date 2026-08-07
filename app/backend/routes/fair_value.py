from __future__ import annotations
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from app.backend.authorization import investment_writer
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import FairValueListResponse, FairValueProposalResponse, FairValueReviewRequest, FairValueHistoryResponse, FairValueBatchRequest, FairValueBatchResponse, DCFAssumptionsRequest, DCFValuationResponse, ComparableValuationResponse
router=APIRouter(prefix='/api/v1/fair-value',tags=['Fair Value'])

@router.get('/proposals',response_model=FairValueListResponse,summary='Lista propozycji Fair Value',description='Zwraca automatyczne propozycje wyceny wraz ze statusem ręcznej weryfikacji.',operation_id='fair_value.proposals.list')
def proposals(api:Annotated[BackendAPI,Depends(get_backend_api)],status:str=Query(default='')): return api.fair_value_proposals(status=status)

@router.post('/proposals/batch',response_model=FairValueBatchResponse,dependencies=[Depends(investment_writer)],summary='Wylicz wiele propozycji Fair Value',description='Wylicza propozycje dla wszystkich spółek z danymi fundamentalnymi albo tylko dla spółek bez wcześniejszej propozycji.',operation_id='fair_value.proposals.batch')
def batch(payload:FairValueBatchRequest,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try:return api.fair_value_create_batch(mode=payload.mode)
    except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc

@router.post('/proposals/{proposal_id}/review',response_model=FairValueProposalResponse,dependencies=[Depends(investment_writer)],summary='Zweryfikuj propozycję Fair Value',description='Zatwierdza albo odrzuca propozycję. Tylko zatwierdzona wartość trafia do Watchlisty.',operation_id='fair_value.proposals.review')
def review(proposal_id:int,payload:FairValueReviewRequest,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try:return api.fair_value_review(proposal_id=proposal_id,action=payload.action,note=payload.note)
    except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc

@router.post('/proposals/{market}/{ticker}',response_model=FairValueProposalResponse,dependencies=[Depends(investment_writer)],summary='Wylicz propozycję Fair Value',description='Buduje ważoną propozycję Fair Value z dostępnych danych fundamentalnych i zapisuje ją jako PENDING.',operation_id='fair_value.proposals.create')
def create(market:str,ticker:str,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try:return api.fair_value_create(market=market,ticker=ticker)
    except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc

@router.get('/history',response_model=FairValueHistoryResponse,summary='Historia Fair Value',description='Zwraca historię propozycji oraz decyzji weryfikacyjnych.',operation_id='fair_value.history')
def history(api:Annotated[BackendAPI,Depends(get_backend_api)],market:str='',ticker:str=''): return api.fair_value_history(market=market,ticker=ticker)



@router.post(
    "/dcf/{market}/{ticker}",
    response_model=DCFValuationResponse,
    summary="Wylicz DCF dla spółki",
    description="Wylicza 10-letni lub konfigurowalny model Discounted Cash Flow z jawnie pokazanymi założeniami, terminal value, enterprise value, equity value i wartością na akcję.",
    operation_id="fair_value.dcf.calculate",
)
def dcf_calculate(
    market: str,
    ticker: str,
    payload: DCFAssumptionsRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    try:
        return api.dcf_valuation(
            market=market,
            ticker=ticker,
            forecast_years=payload.forecast_years,
            forecast_growth_pct=payload.forecast_growth_pct,
            wacc_pct=payload.wacc_pct,
            terminal_growth_pct=payload.terminal_growth_pct,
            margin_of_safety_pct=payload.margin_of_safety_pct,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@router.get(
    "/comparables/{market}/{ticker}",
    response_model=ComparableValuationResponse,
    summary="Wylicz wycenę porównawczą spółki",
    description="Wylicza Bear/Base/Bull na podstawie median i kwartylów P/E, EV/EBITDA, P/BV i P/S spółek porównywalnych. W pierwszej kolejności używa sektora, a przy zbyt małej próbie jawnie przechodzi na rynek.",
    operation_id="fair_value.comparables.calculate",
)
def comparable_calculate(
    market: str,
    ticker: str,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    try:
        return api.comparable_valuation(market=market, ticker=ticker)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
