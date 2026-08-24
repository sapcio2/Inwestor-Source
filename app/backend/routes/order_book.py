from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field

from app.backend.authorization import (
    CurrentIdentity,
    authenticated_user,
    get_current_identity,
    investment_writer,
)
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.order_book_provider import OrderBookProviderError, fetch_order_book


router = APIRouter(
    prefix="/api/v1/order-book",
    dependencies=[Depends(authenticated_user)],
    tags=["Order Book"],
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrackedTickerRequest(StrictModel):
    ticker: str = Field(min_length=1, max_length=15)


def _connection(api: BackendAPI):
    connection = getattr(api, "connection", None)
    if connection is None:
        raise HTTPException(status_code=503, detail="Brak połączenia z bazą danych.")
    return connection


def _ensure_table(connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS order_book_watch (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            market TEXT NOT NULL DEFAULT 'GPW',
            ticker TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE,
            UNIQUE(user_id, market, ticker)
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_order_book_watch_user "
        "ON order_book_watch(user_id, market, ticker)"
    )
    connection.commit()


def _normalize_ticker(value: str) -> str:
    ticker = value.strip().upper()
    if not ticker or len(ticker) > 15 or not all(ch.isalnum() or ch == "_" for ch in ticker):
        raise HTTPException(status_code=422, detail="Nieprawidłowy ticker.")
    return ticker


def _tracked(connection, user_id: int) -> list[dict]:
    _ensure_table(connection)
    rows = connection.execute(
        """
        SELECT market,ticker,created_at
        FROM order_book_watch
        WHERE user_id=?
        ORDER BY ticker COLLATE NOCASE
        """,
        (user_id,),
    ).fetchall()
    return [
        {
            "market": str(row["market"] if hasattr(row, "keys") else row[0]),
            "ticker": str(row["ticker"] if hasattr(row, "keys") else row[1]),
            "created_at": str(row["created_at"] if hasattr(row, "keys") else row[2]),
        }
        for row in rows
    ]


@router.get(
    "",
    summary="Pobierz prywatną listę arkuszy",
    description=(
        "Zwraca prywatną listę tickerów GPW zapisanych przez bieżącego użytkownika "
        "wyłącznie do ręcznego, informacyjnego podglądu pięciu poziomów BID i ASK."
    ),
    operation_id="order_book.list",
)
def list_order_books(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    user_id = int(identity.user["id"])
    return {"items": _tracked(_connection(api), user_id)}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(investment_writer)],
    summary="Dodaj ticker do podglądu arkusza",
    description=(
        "Dodaje ticker GPW do prywatnej listy Order Book Viewer bieżącego użytkownika. "
        "Operacja nie zmienia Watchlisty, zleceń ani danych decyzyjnych."
    ),
    operation_id="order_book.add",
)
def add_order_book(
    body: TrackedTickerRequest,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    user_id = int(identity.user["id"])
    ticker = _normalize_ticker(body.ticker)
    connection = _connection(api)
    _ensure_table(connection)
    connection.execute(
        "INSERT OR IGNORE INTO order_book_watch(user_id,market,ticker) VALUES(?,?,?)",
        (user_id, "GPW", ticker),
    )
    connection.commit()
    return {"status": "added", "ticker": ticker, "items": _tracked(connection, user_id)}


@router.delete(
    "/{ticker}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(investment_writer)],
    summary="Usuń ticker z podglądu arkusza",
    description=(
        "Usuwa wskazany ticker wyłącznie z prywatnej listy informacyjnego podglądu "
        "arkusza zleceń bieżącego użytkownika."
    ),
    operation_id="order_book.delete",
)
def delete_order_book(
    ticker: str,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
):
    user_id = int(identity.user["id"])
    normalized = _normalize_ticker(ticker)
    connection = _connection(api)
    _ensure_table(connection)
    connection.execute(
        "DELETE FROM order_book_watch WHERE user_id=? AND market='GPW' AND ticker=?",
        (user_id, normalized),
    )
    connection.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{ticker}/snapshot",
    summary="Pobierz informacyjny arkusz 5×5",
    description=(
        "Pobiera z GraGieldowa.pl ręczny, opóźniony snapshot pięciu poziomów BID i ASK "
        "dla tickera znajdującego się na prywatnej liście użytkownika. Dane nie trafiają "
        "do canonical price, Decision Center, skanera, zleceń ani automatyzacji."
    ),
    operation_id="order_book.snapshot",
)
def order_book_snapshot(
    ticker: str,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    user_id = int(identity.user["id"])
    normalized = _normalize_ticker(ticker)
    connection = _connection(api)
    tracked = {item["ticker"] for item in _tracked(connection, user_id)}
    if normalized not in tracked:
        raise HTTPException(status_code=404, detail="Ticker nie jest dodany do prywatnego podglądu.")
    try:
        return fetch_order_book(normalized)
    except OrderBookProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@router.post(
    "/refresh",
    summary="Odśwież wszystkie obserwowane arkusze",
    description=(
        "Ręcznie pobiera opóźnione snapshoty arkusza zleceń tylko dla tickerów zapisanych "
        "przez bieżącego użytkownika i zwraca wyniki do warstwy UI."
    ),
    operation_id="order_book.refresh_all",
)
def refresh_all_order_books(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> dict:
    user_id = int(identity.user["id"])
    items = _tracked(_connection(api), user_id)
    snapshots: list[dict] = []
    for item in items:
        ticker = item["ticker"]
        try:
            snapshots.append({"ticker": ticker, "ok": True, "snapshot": fetch_order_book(ticker)})
        except OrderBookProviderError as error:
            snapshots.append({"ticker": ticker, "ok": False, "error": str(error)})
    return {"items": snapshots}
