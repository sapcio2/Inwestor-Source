from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.backend.authorization import investment_writer
from app.backend.dependencies import BackendAPI, get_backend_api

router = APIRouter(prefix="/api/v1/automation", tags=["Automation"])


@router.get(
    "/status",
    summary="Pobierz stan automatyzacji",
    description=(
        "Zwraca informację, czy pełna aktualizacja jest aktualnie uruchomiona, "
        "dane aktywnego i ostatniego uruchomienia, ustawienia automatyzacji "
        "oraz listę etapów canonical full-update orchestratora."
    ),
    operation_id="automation.status",
)
def get_automation_status(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    return api.automation_status()


@router.get(
    "/settings",
    summary="Pobierz ustawienia automatyzacji",
    description=(
        "Zwraca ustawienia używane przez istniejący silnik pełnej aktualizacji "
        "oraz listę etapów dostępnych w canonical automation pipeline."
    ),
    operation_id="automation.settings",
)
def get_automation_settings(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    return api.automation_settings()


@router.get(
    "/runs",
    summary="Pobierz historię pełnych aktualizacji",
    description=(
        "Zwraca ostatnie uruchomienia automatyzacji w kolejności od najnowszego, "
        "wraz ze statusem, trybem, czasem trwania i podsumowaniem."
    ),
    operation_id="automation.runs.list",
)
def get_automation_runs(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    limit: int = Query(default=20, ge=1, le=100),
) -> dict:
    return api.automation_recent_runs(limit=limit)


@router.get(
    "/runs/{run_id}",
    summary="Pobierz szczegóły pełnej aktualizacji",
    description=(
        "Zwraca wskazane uruchomienie automatyzacji oraz pełną listę jego etapów "
        "z czasem wykonania, liczbą przetworzonych elementów, komunikatem i błędem."
    ),
    operation_id="automation.runs.get",
)
def get_automation_run(
    run_id: int,
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    try:
        return api.automation_run_details(run_id=run_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post(
    "/full-update",
    dependencies=[Depends(investment_writer)],
    summary="Uruchom pełną aktualizację",
    description=(
        "Uruchamia webowy full-update: backup, notowania, skaner, fundamenty, ranking, "
        "alerty, kontrolę danych, wydarzenia i raport. Import XTB jest celowo wyłączony "
        "z tego przebiegu i pozostaje ręcznym uploadem XLSX/CSV w widoku Import XTB. "
        "Wywołanie jest jeszcze synchroniczne; wykonanie w tle będzie kolejnym etapem."
    ),
    operation_id="automation.full_update.run",
)
def run_full_update(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    try:
        return api.automation_run_full_update()
    except RuntimeError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
