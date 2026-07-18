from dataclasses import dataclass


@dataclass
class CashSummary:
    total: float
    reserved: float
    available: float
    by_account: dict[str, float]


def cash_summary(conn) -> CashSummary:
    rows = conn.execute("""
        SELECT
            account_number,
            ROUND(SUM(amount), 2) AS amount
        FROM (
            SELECT account_number, amount
            FROM cash_operations

            UNION ALL

            SELECT account_number, amount
            FROM trades
        )
        GROUP BY account_number
        ORDER BY account_number
    """).fetchall()

    by_account = {}
    total = 0.0

    for row in rows:
        amount = float(row["amount"] or 0.0)
        by_account[row["account_number"]] = amount
        total += amount

    reserved_row = conn.execute("""
        SELECT COALESCE(SUM(reserved_amount), 0) AS reserved
        FROM pending_orders
        WHERE status = 'ACTIVE'
          AND side = 'BUY'
    """).fetchone()

    reserved = float(reserved_row["reserved"] or 0.0)
    available = total - reserved

    return CashSummary(
        total=round(total, 2),
        reserved=round(reserved, 2),
        available=round(available, 2),
        by_account=by_account,
    )
