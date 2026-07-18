from dataclasses import dataclass


@dataclass
class CashSummary:
    total: float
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

    return CashSummary(
        total=round(total, 2),
        by_account=by_account,
    )
