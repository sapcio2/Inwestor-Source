from dataclasses import dataclass

from app.core.services.order_status import OrderStatus


@dataclass
class CashSummary:
    total: float
    reserved: float
    available: float

    by_account: dict[str, float]
    reserved_by_account: dict[str, float]
    available_by_account: dict[str, float]


def cash_summary(conn, user_id=None) -> CashSummary:
    if user_id is None:
        cash_rows = conn.execute(
            """
            SELECT account_number, ROUND(SUM(amount), 2) AS amount
            FROM (
                SELECT account_number, amount FROM cash_operations
                UNION ALL
                SELECT account_number, amount FROM trades
            )
            GROUP BY account_number ORDER BY account_number
            """
        ).fetchall()
    else:
        cash_rows = conn.execute(
            """
            SELECT account_number, ROUND(SUM(amount), 2) AS amount
            FROM (
                SELECT c.account_number, c.amount
                FROM cash_operations c
                JOIN cash_operation_owners o ON o.cash_operation_id=c.id AND o.user_id=?
                UNION ALL
                SELECT t.account_number, t.amount
                FROM trades t
                JOIN trade_owners o ON o.trade_id=t.id AND o.user_id=?
            )
            GROUP BY account_number ORDER BY account_number
            """, (int(user_id), int(user_id))
        ).fetchall()

    if user_id is None:
        reserved_rows = conn.execute(
            """
            SELECT account_number, ROUND(COALESCE(SUM(reserved_amount),0),2) AS reserved
            FROM pending_orders WHERE status=? AND side='BUY'
            GROUP BY account_number ORDER BY account_number
            """, (OrderStatus.ACTIVE,)
        ).fetchall()
    else:
        reserved_rows = conn.execute(
            """
            SELECT p.account_number, ROUND(COALESCE(SUM(p.reserved_amount),0),2) AS reserved
            FROM pending_orders p
            JOIN pending_order_owners o ON o.pending_order_id=p.id AND o.user_id=?
            WHERE p.status=? AND p.side='BUY'
            GROUP BY p.account_number ORDER BY p.account_number
            """, (int(user_id), OrderStatus.ACTIVE)
        ).fetchall()

    by_account: dict[str, float] = {}
    reserved_by_account: dict[str, float] = {}
    available_by_account: dict[str, float] = {}

    for row in cash_rows:
        account_number = str(row["account_number"] or "")
        amount = float(row["amount"] or 0.0)

        by_account[account_number] = round(amount, 2)

    for row in reserved_rows:
        account_number = str(row["account_number"] or "")
        reserved_amount = float(row["reserved"] or 0.0)

        reserved_by_account[account_number] = round(
            reserved_amount,
            2,
        )

    account_numbers = set(by_account) | set(reserved_by_account)

    for account_number in account_numbers:
        account_cash = by_account.get(account_number, 0.0)
        account_reserved = reserved_by_account.get(
            account_number,
            0.0,
        )

        available_by_account[account_number] = round(
            account_cash - account_reserved,
            2,
        )

    total = round(sum(by_account.values()), 2)
    reserved = round(sum(reserved_by_account.values()), 2)
    available = round(sum(available_by_account.values()), 2)

    return CashSummary(
        total=total,
        reserved=reserved,
        available=available,
        by_account=by_account,
        reserved_by_account=reserved_by_account,
        available_by_account=available_by_account,
    )
