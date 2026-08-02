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
    tags=["orders"],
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
)
def list_orders(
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
            status=order_status,
            account_number=account_number,
            ticker=ticker,
        )
    except Exception as error:
        _raise_http(error)


@router.get(
    "/{order_id}",
    response_model=PendingOrderResponse,
)
def get_order(
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        return api.order_get(order_id)
    except Exception as error:
        _raise_http(error)


@router.post(
    "",
    response_model=PendingOrderMutationResponse,
    status_code=201,
)
def create_order(
    request: PendingOrderWriteRequest,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        order = api.order_create(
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
)
def update_order(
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
)
def execute_order(
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        order = api.order_execute(order_id)
    except Exception as error:
        _raise_http(error)

    return {
        "status": "executed",
        "order": order,
    }


@router.post(
    "/{order_id}/cancel",
    response_model=PendingOrderMutationResponse,
)
def cancel_order(
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        order = api.order_cancel(order_id)
    except Exception as error:
        _raise_http(error)

    return {
        "status": "cancelled",
        "order": order,
    }


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_order(
    order_id: int,
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
):
    try:
        api.order_delete(order_id)
    except Exception as error:
        _raise_http(error)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
