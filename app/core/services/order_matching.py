from __future__ import annotations

from datetime import datetime
import sqlite3
from typing import Any

from app.core.services.order_side import OrderSide
from app.core.services.order_status import OrderStatus


_PRICE_EPSILON = 0.000001
_QUANTITY_EPSILON = 0.000001


def _parse_datetime(value: str) -> datetime | None:
    """Zamienia typowe formaty dat z aplikacji i eksportu XTB na datetime."""
    text = str(value or "").strip()
    if not text:
        return None

    normalized = text.replace("Z", "+00:00")

    try:
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is not None:
            parsed = parsed.replace(tzinfo=None)
        return parsed
    except ValueError:
        pass

    formats = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d.%m.%Y %H:%M:%S",
        "%d.%m.%Y %H:%M",
    )

    for date_format in formats:
        try:
            return datetime.strptime(text, date_format)
        except ValueError:
            continue

    return None


def _same_quantity(left: float, right: float) -> bool:
    return abs(float(left) - float(right)) <= _QUANTITY_EPSILON


def _price_matches(side: str, trade_price: float, limit_price: float) -> bool:
    side = str(side or "").upper().strip()
    trade_price = float(trade_price)
    limit_price = float(limit_price)

    if side == OrderSide.BUY:
        return trade_price <= limit_price + _PRICE_EPSILON

    if side == OrderSide.SELL:
        return trade_price + _PRICE_EPSILON >= limit_price

    return False


def _trade_is_not_older(
    trade_time: str,
    order_created_at: str,
) -> bool:
    trade_date = _parse_datetime(trade_time)
    order_date = _parse_datetime(order_created_at)

    # Przy nierozpoznanym formacie nie wykonujemy automatycznego dopasowania.
    if trade_date is None or order_date is None:
        return False

    return trade_date >= order_date


def match_pending_orders(
    connection: sqlite3.Connection,
) -> dict[str, Any]:
    """
    Dopasowuje aktywne zlecenia do istniejących transakcji XTB.

    Zlecenie jest realizowane automatycznie tylko wtedy, gdy istnieje
    dokładnie jedno jednoznaczne dopasowanie.
    """
    active_orders = connection.execute(
        """
        SELECT
            id,
            created_at,
            account_number,
            account_type,
            ticker,
            side,
            quantity,
            limit_price
        FROM pending_orders
        WHERE status = ?
        ORDER BY created_at, id
        """,
        (OrderStatus.ACTIVE,),
    ).fetchall()

    matched: list[dict[str, Any]] = []
    ambiguous: list[dict[str, Any]] = []

    used_trade_ids: set[int] = set()

    for order in active_orders:
        trades = connection.execute(
            """
            SELECT
                id,
                xtb_id,
                trade_time,
                account_number,
                account_type,
                ticker,
                side,
                quantity,
                price
            FROM trades
            WHERE UPPER(TRIM(account_number)) = UPPER(TRIM(?))
              AND UPPER(TRIM(ticker)) = UPPER(TRIM(?))
              AND UPPER(TRIM(side)) = UPPER(TRIM(?))
            ORDER BY trade_time, id
            """,
            (
                order["account_number"],
                order["ticker"],
                order["side"],
            ),
        ).fetchall()

        candidates = []

        for trade in trades:
            trade_id = int(trade["id"])

            if trade_id in used_trade_ids:
                continue

            if not _same_quantity(
                trade["quantity"],
                order["quantity"],
            ):
                continue

            if not _price_matches(
                order["side"],
                trade["price"],
                order["limit_price"],
            ):
                continue

            if not _trade_is_not_older(
                trade["trade_time"],
                order["created_at"],
            ):
                continue

            candidates.append(trade)

        if len(candidates) == 1:
            trade = candidates[0]

            connection.execute(
                """
                UPDATE pending_orders
                SET status = ?
                WHERE id = ?
                  AND status = ?
                """,
                (
                    OrderStatus.EXECUTED,
                    order["id"],
                    OrderStatus.ACTIVE,
                ),
            )

            used_trade_ids.add(int(trade["id"]))

            matched.append(
                {
                    "order_id": int(order["id"]),
                    "trade_id": int(trade["id"]),
                    "xtb_id": trade["xtb_id"],
                    "ticker": order["ticker"],
                    "side": order["side"],
                    "quantity": float(order["quantity"]),
                    "limit_price": float(order["limit_price"]),
                    "execution_price": float(trade["price"]),
                    "trade_time": trade["trade_time"],
                }
            )

        elif len(candidates) > 1:
            ambiguous.append(
                {
                    "order_id": int(order["id"]),
                    "ticker": order["ticker"],
                    "side": order["side"],
                    "quantity": float(order["quantity"]),
                    "candidate_count": len(candidates),
                }
            )

    connection.commit()

    return {
        "matched_count": len(matched),
        "ambiguous_count": len(ambiguous),
        "matched": matched,
        "ambiguous": ambiguous,
    }
