from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import sqlite3
from typing import Any

from app.core.event_bus import EventBus, event_bus
from app.core.services.order_side import OrderSide, normalize_order_side
from app.core.services.order_status import (
    OrderStatus,
    is_active_order,
    is_finished_order,
    is_known_order_status,
    normalize_order_status,
)
from app.portfolio.cash import cash_summary


class PendingOrderError(ValueError):
    pass


class PendingOrderNotFoundError(PendingOrderError):
    pass


class PendingOrderConflictError(PendingOrderError):
    pass


class InsufficientCashError(PendingOrderError):
    def __init__(self, *, available: float, required: float):
        self.available = round(float(available), 2)
        self.required = round(float(required), 2)
        self.missing = round(max(0.0, self.required - self.available), 2)
        super().__init__(
            "Brak wystarczających środków. "
            f"Dostępne: {self.available:.2f} PLN, "
            f"wymagane: {self.required:.2f} PLN."
        )


@dataclass(frozen=True, slots=True)
class PendingOrder:
    id: int
    created_at: str
    account_number: str
    account_type: str
    ticker: str
    side: str
    quantity: float
    limit_price: float
    reserved_amount: float
    currency: str
    status: str
    source: str
    note: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PendingOrderService:
    EVENT_CREATED = "orders.created"
    EVENT_UPDATED = "orders.updated"
    EVENT_EXECUTED = "orders.executed"
    EVENT_CANCELLED = "orders.cancelled"
    EVENT_DELETED = "orders.deleted"

    def __init__(
        self,
        connection: sqlite3.Connection,
        event_bus_instance: EventBus = event_bus,
    ):
        self.connection = connection
        self._event_bus = event_bus_instance

    def list_orders(
        self,
        user_id: int | None = None,
        *,
        status: str | None = None,
        account_number: str | None = None,
        ticker: str | None = None,
    ) -> dict[str, Any]:
        where = []
        params: list[Any] = []
        if user_id is not None:
            where.append(
                "EXISTS (SELECT 1 FROM pending_order_owners o "
                "WHERE o.pending_order_id = pending_orders.id AND o.user_id = ?)"
            )
            params.append(int(user_id))

        if status:
            status = normalize_order_status(status)
            if not is_known_order_status(status):
                raise PendingOrderError(
                    f"Nieobsługiwany status: {status}."
                )
            where.append("UPPER(TRIM(status)) = ?")
            params.append(status)

        if account_number:
            where.append("TRIM(account_number) = ?")
            params.append(account_number.strip())

        if ticker:
            where.append("UPPER(TRIM(ticker)) = ?")
            params.append(ticker.strip().upper())

        clause = (
            "WHERE " + " AND ".join(where)
            if where
            else ""
        )

        rows = self.connection.execute(
            f"""
            SELECT
                id, created_at, account_number, account_type,
                ticker, side, quantity, limit_price,
                reserved_amount, currency, status, source, note
            FROM pending_orders
            {clause}
            ORDER BY
                CASE WHEN UPPER(TRIM(status)) = ? THEN 0 ELSE 1 END,
                account_type,
                ticker,
                id DESC
            """,
            [*params, OrderStatus.ACTIVE],
        ).fetchall()

        items = [
            self._row_to_order(row)
            for row in rows
        ]
        active = [
            item
            for item in items
            if is_active_order(item.status)
        ]

        return {
            "total": len(items),
            "active_count": len(active),
            "reserved_total": round(
                sum(
                    item.reserved_amount
                    for item in active
                    if item.side == OrderSide.BUY
                ),
                2,
            ),
            "items": [
                item.to_dict()
                for item in items
            ],
        }

    def get_order(self, order_id: int) -> PendingOrder:
        row = self.connection.execute(
            """
            SELECT
                id, created_at, account_number, account_type,
                ticker, side, quantity, limit_price,
                reserved_amount, currency, status, source, note
            FROM pending_orders
            WHERE id = ?
            """,
            (int(order_id),),
        ).fetchone()

        if row is None:
            raise PendingOrderNotFoundError(
                f"Nie znaleziono zlecenia {order_id}."
            )

        return self._row_to_order(row)

    def create_order(self, **values: Any) -> PendingOrder:
        data = self._validate(**values)
        self._validate_cash(
            data,
            reusable_reservation=0.0,
        )

        try:
            cursor = self.connection.execute(
                """
                INSERT INTO pending_orders (
                    created_at, account_number, account_type,
                    ticker, side, quantity, limit_price,
                    reserved_amount, currency, status,
                    source, note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().isoformat(timespec="seconds"),
                    data["account_number"],
                    data["account_type"],
                    data["ticker"],
                    data["side"],
                    data["quantity"],
                    data["limit_price"],
                    data["reserved_amount"],
                    data["currency"],
                    OrderStatus.ACTIVE,
                    data["source"],
                    data["note"],
                ),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

        order = self.get_order(int(cursor.lastrowid))
        self._publish(self.EVENT_CREATED, order)
        return order

    def update_order(
        self,
        order_id: int,
        **values: Any,
    ) -> PendingOrder:
        current = self.get_order(order_id)

        if not is_active_order(current.status):
            raise PendingOrderConflictError(
                "Można edytować wyłącznie aktywne zlecenie."
            )

        data = self._validate(
            source=current.source,
            **values,
        )

        reusable = (
            current.reserved_amount
            if (
                current.account_number == data["account_number"]
                and current.side == OrderSide.BUY
                and current.currency == "PLN"
            )
            else 0.0
        )

        self._validate_cash(
            data,
            reusable_reservation=reusable,
        )

        try:
            cursor = self.connection.execute(
                """
                UPDATE pending_orders
                SET
                    account_number = ?,
                    account_type = ?,
                    ticker = ?,
                    side = ?,
                    quantity = ?,
                    limit_price = ?,
                    reserved_amount = ?,
                    currency = ?,
                    note = ?
                WHERE id = ?
                  AND status = ?
                """,
                (
                    data["account_number"],
                    data["account_type"],
                    data["ticker"],
                    data["side"],
                    data["quantity"],
                    data["limit_price"],
                    data["reserved_amount"],
                    data["currency"],
                    data["note"],
                    int(order_id),
                    OrderStatus.ACTIVE,
                ),
            )

            if cursor.rowcount != 1:
                raise PendingOrderConflictError(
                    "Zlecenie nie jest już aktywne."
                )

            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

        order = self.get_order(order_id)
        self._publish(self.EVENT_UPDATED, order)
        return order

    def execute_order(self, order_id: int) -> PendingOrder:
        order = self._change_status(
            order_id,
            OrderStatus.EXECUTED,
        )
        self._publish(self.EVENT_EXECUTED, order)
        return order

    def cancel_order(self, order_id: int) -> PendingOrder:
        order = self._change_status(
            order_id,
            OrderStatus.CANCELLED,
        )
        self._publish(self.EVENT_CANCELLED, order)
        return order

    def delete_order(self, order_id: int) -> PendingOrder:
        current = self.get_order(order_id)

        if not is_finished_order(current.status):
            raise PendingOrderConflictError(
                "Aktywne zlecenie należy najpierw anulować "
                "albo oznaczyć jako zrealizowane."
            )

        try:
            self.connection.execute(
                "DELETE FROM pending_orders WHERE id = ?",
                (int(order_id),),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

        self._publish(self.EVENT_DELETED, current)
        return current

    def _change_status(
        self,
        order_id: int,
        target_status: str,
    ) -> PendingOrder:
        current = self.get_order(order_id)

        if not is_active_order(current.status):
            raise PendingOrderConflictError(
                "Status można zmienić wyłącznie "
                "dla aktywnego zlecenia."
            )

        try:
            cursor = self.connection.execute(
                """
                UPDATE pending_orders
                SET status = ?
                WHERE id = ?
                  AND status = ?
                """,
                (
                    target_status,
                    int(order_id),
                    OrderStatus.ACTIVE,
                ),
            )

            if cursor.rowcount != 1:
                raise PendingOrderConflictError(
                    "Zlecenie nie jest już aktywne."
                )

            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

        return self.get_order(order_id)

    def _validate_cash(
        self,
        data: dict[str, Any],
        *,
        reusable_reservation: float,
    ) -> None:
        if (
            data["side"] != OrderSide.BUY
            or data["currency"] != "PLN"
        ):
            return

        summary = cash_summary(self.connection)
        available = float(
            summary.available_by_account.get(
                data["account_number"],
                0.0,
            )
        )
        available += float(reusable_reservation)

        if data["reserved_amount"] > available + 0.000001:
            raise InsufficientCashError(
                available=available,
                required=data["reserved_amount"],
            )

    def _publish(
        self,
        event_name: str,
        order: PendingOrder | dict[str, Any] | Any,
    ) -> None:
        def value(name: str, default: Any = "") -> Any:
            if isinstance(order, dict):
                return order.get(name, default)
            return getattr(order, name, default)

        self._event_bus.publish(
            event_name,
            order_id=int(value("id", 0)),
            ticker=str(value("ticker", "")).upper(),
            status=str(value("status", "")).upper(),
            side=str(value("side", "")).upper(),
            account_number=str(value("account_number", "")),
        )

    @staticmethod
    def _validate(
        *,
        account_number: str,
        account_type: str,
        ticker: str,
        side: str,
        quantity: float,
        limit_price: float,
        currency: str = "PLN",
        note: str = "",
        source: str = "WEB",
    ) -> dict[str, Any]:
        account_number = str(account_number).strip()
        account_type = str(account_type).strip().upper()
        ticker = str(ticker).strip().upper()
        side = normalize_order_side(side, default="")
        currency = str(currency).strip().upper()
        note = str(note).strip()
        source = str(source).strip().upper() or "WEB"

        if not account_number:
            raise PendingOrderError(
                "Numer rachunku jest wymagany."
            )
        if not account_type:
            raise PendingOrderError(
                "Typ rachunku jest wymagany."
            )
        if not ticker:
            raise PendingOrderError(
                "Ticker jest wymagany."
            )
        if side not in {
            OrderSide.BUY,
            OrderSide.SELL,
        }:
            raise PendingOrderError(
                "Strona musi mieć wartość BUY albo SELL."
            )
        if currency not in {
            "PLN",
            "EUR",
            "USD",
        }:
            raise PendingOrderError(
                "Obsługiwane waluty: PLN, EUR i USD."
            )

        quantity = float(quantity)
        limit_price = float(limit_price)

        if quantity <= 0:
            raise PendingOrderError(
                "Ilość musi być większa od zera."
            )
        if limit_price <= 0:
            raise PendingOrderError(
                "Cena limit musi być większa od zera."
            )

        reserved_amount = (
            quantity * limit_price
            if side == OrderSide.BUY
            else 0.0
        )

        return {
            "account_number": account_number,
            "account_type": account_type,
            "ticker": ticker,
            "side": side,
            "quantity": quantity,
            "limit_price": limit_price,
            "reserved_amount": round(
                reserved_amount,
                8,
            ),
            "currency": currency,
            "note": note,
            "source": source,
        }

    @staticmethod
    def _row_to_order(
        row: sqlite3.Row,
    ) -> PendingOrder:
        return PendingOrder(
            id=int(row["id"]),
            created_at=str(row["created_at"] or ""),
            account_number=str(row["account_number"] or ""),
            account_type=str(
                row["account_type"] or ""
            ).upper(),
            ticker=str(row["ticker"] or "").upper(),
            side=normalize_order_side(
                row["side"],
                default=str(row["side"] or "").upper(),
            ),
            quantity=float(row["quantity"] or 0.0),
            limit_price=float(row["limit_price"] or 0.0),
            reserved_amount=float(
                row["reserved_amount"] or 0.0
            ),
            currency=str(
                row["currency"] or ""
            ).upper(),
            status=normalize_order_status(
                row["status"]
            ),
            source=str(
                row["source"] or ""
            ).upper(),
            note=str(row["note"] or ""),
        )
