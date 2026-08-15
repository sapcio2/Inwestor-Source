from __future__ import annotations

from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)

from app.backend.authorization import CurrentIdentity, authenticated_user, get_current_identity, investment_writer
from app.backend.dependencies import (
    BackendAPI,
    get_backend_api,
)
from app.backend.schemas import (
    PendingOrderListResponse,
    PendingOrderMutationResponse,
    PendingOrderResponse,
    PendingOrderWriteRequest,
)
from app.core.services.pending_order_service import (
    InsufficientCashError,
    PendingOrderConflictError,
    PendingOrderError,
    PendingOrderNotFoundError,
)


router = APIRouter(
    prefix="/api/v1/orders",
    dependencies=[Depends(authenticated_user)],
    tags=["Orders"],
)


def _raise_http(error: Exception) -> None:
    if isinstance(
        error,
        PendingOrderNotFoundError,
    ):
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error

    if isinstance(
        error,
        InsufficientCashError,
    ):
        raise HTTPException(
            status_code=409,
            detail={
                "message": str(error),
                "available": error.available,
                "required": error.required,
                "missing": error.missing,
            },
        ) from error

    if isinstance(
        error,
        PendingOrderConflictError,
    ):
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    if isinstance(
        error,
        PendingOrderError,
    ):
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    raise error


@router.get(
    "",
    response_model=PendingOrderListResponse,
    summary="Pobierz listę zleceń",
    description="Zwraca zlecenia z filtrami statusu, rachunku i tickera.",
    response_description="Lista zleceń i podsumowanie rezerwacji.",
    operation_id="orders.list",
)
def list_orders(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
    order_status: Literal[
        "ACTIVE",
        "EXECUTED",
        "CANCELLED",
    ] | None = Query(
        default=None,
        alias="status",
    ),
    account_number: str | None = None,
    ticker: str | None = None,
):
    try:
        return api.order_list(
            user_id=int(identity.user["id"]),
            status=order_status,
            account_number=account_number,
            ticker=ticker,
        )
    except Exception as error:
        _raise_http(error)


@router.get(
    "/{order_id}",
    response_model=PendingOrderResponse,
    summary="Pobierz zlecenie",
    description="Zwraca pojedyncze zlecenie według identyfikatora.",
    response_description="Szczegóły zlecenia.",
    operation_id="orders.get",
)
def get_order(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        return api.order_get(order_id, user_id=int(identity.user["id"]))
    except Exception as error:
        _raise_http(error)


@router.post(
    "",
    response_model=PendingOrderMutationResponse,
    status_code=201,
    summary="Utwórz zlecenie",
    description="Tworzy aktywne zlecenie i dla BUY w PLN rezerwuje środki.",
    response_description="Utworzone zlecenie.",
    operation_id="orders.create",
    dependencies=[Depends(investment_writer)],
)
def create_order(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    request: PendingOrderWriteRequest,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        order = api.order_create(
            user_id=int(identity.user["id"]),
            **request.model_dump(),
            source="WEB",
        )
    except Exception as error:
        _raise_http(error)

    return {
        "status": "created",
        "order": order,
    }


@router.put(
    "/{order_id}",
    response_model=PendingOrderMutationResponse,
    summary="Edytuj aktywne zlecenie",
    description="Aktualizuje aktywne zlecenie i ponownie przelicza rezerwację.",
    response_description="Zaktualizowane zlecenie.",
    operation_id="orders.update",
    dependencies=[Depends(investment_writer)],
)
def update_order(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    order_id: int,
    request: PendingOrderWriteRequest,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        order = api.order_update(
            order_id,
            user_id=int(identity.user["id"]),
            **request.model_dump(),
        )
    except Exception as error:
        _raise_http(error)

    return {
        "status": "updated",
        "order": order,
    }


@router.post(
    "/{order_id}/execute",
    response_model=PendingOrderMutationResponse,
    summary="Oznacz zlecenie jako zrealizowane",
    description="Zmienia status aktywnego zlecenia na EXECUTED.",
    response_description="Zrealizowane zlecenie.",
    operation_id="orders.execute",
    dependencies=[Depends(investment_writer)],
)
def execute_order(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        order = api.order_execute(order_id, user_id=int(identity.user["id"]))
    except Exception as error:
        _raise_http(error)

    return {
        "status": "executed",
        "order": order,
    }


@router.post(
    "/{order_id}/cancel",
    response_model=PendingOrderMutationResponse,
    summary="Anuluj aktywne zlecenie",
    description="Zmienia status aktywnego zlecenia na CANCELLED.",
    response_description="Anulowane zlecenie.",
    operation_id="orders.cancel",
    dependencies=[Depends(investment_writer)],
)
def cancel_order(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        order = api.order_cancel(order_id, user_id=int(identity.user["id"]))
    except Exception as error:
        _raise_http(error)

    return {
        "status": "cancelled",
        "order": order,
    }


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Usuń zakończone zlecenie",
    description="Usuwa zlecenie wyłącznie w statusie EXECUTED lub CANCELLED.",
    operation_id="orders.delete",
    dependencies=[Depends(investment_writer)],
)
def delete_order(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        api.order_delete(order_id, user_id=int(identity.user["id"]))
    except Exception as error:
        _raise_http(error)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
