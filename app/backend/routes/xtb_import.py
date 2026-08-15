from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status

from app.backend.authorization import CurrentIdentity, get_current_identity, investment_writer
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import XTBImportPreviewResponse, XTBImportResultResponse

router = APIRouter(
    prefix="/api/v1/imports/xtb",
    dependencies=[Depends(investment_writer)],
    tags=["Imports"],
)


def _bad_request(error: ValueError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post(
    "/preview",
    response_model=XTBImportPreviewResponse,
    summary="Sprawdź raport XTB",
    description=(
        "Waliduje przesłany raport CSV lub XLSX XTB i zwraca jego podgląd bez zapisywania "
        "transakcji ani operacji gotówkowych w bazie danych."
    ),
    operation_id="imports.xtb.preview",
)
def preview_xtb_report(
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    filename: str = Query(min_length=1, max_length=255),
    content: bytes = Body(media_type="application/octet-stream"),
) -> XTBImportPreviewResponse:
    try:
        return XTBImportPreviewResponse.model_validate(
            api.xtb_import_preview(filename=filename, content=content)
        )
    except ValueError as error:
        raise _bad_request(error) from error


@router.post(
    "",
    response_model=XTBImportResultResponse,
    summary="Importuj raport XTB",
    description=(
        "Importuje zweryfikowany raport CSV lub XLSX XTB do bazy danych i zwraca liczbę "
        "dodanych transakcji, operacji gotówkowych oraz ostrzeżenia importera."
    ),
    operation_id="imports.xtb.create",
)
def import_xtb_report(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    filename: str = Query(min_length=1, max_length=255),
    content: bytes = Body(media_type="application/octet-stream"),
) -> XTBImportResultResponse:
    try:
        return XTBImportResultResponse.model_validate(
            api.xtb_import_file(
                filename=filename,
                content=content,
                user_id=int(identity.user["id"]),
            )
        )
    except ValueError as error:
        raise _bad_request(error) from error
