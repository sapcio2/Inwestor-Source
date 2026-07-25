from __future__ import annotations

from datetime import datetime
import sqlite3
from typing import Any

from app.core.services.account_type import AccountType
from app.portfolio.positions import valued_positions


def get_ike_settings(connection: sqlite3.Connection) -> dict[str, float]:
    defaults = {
        "annual_limit": 0.0,
        "year": float(datetime.now().year),
        "target_cash_reserve_pct": 10.0,
    }
    rows = connection.execute(
        "SELECT key,value FROM ike_settings"
    ).fetchall()
    for row in rows:
        try:
            defaults[row["key"]] = float(row["value"])
        except (TypeError, ValueError):
            pass
    return defaults


def save_ike_setting(
    connection: sqlite3.Connection,
    key: str,
    value: float,
) -> None:
    connection.execute(
        """
        INSERT INTO ike_settings(key,value)
        VALUES(?,?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value
        """,
        (key, str(value)),
    )
    connection.commit()


def ike_summary(connection: sqlite3.Connection) -> dict[str, Any]:
    settings = get_ike_settings(connection)
    year = int(settings["year"])
    positions = [
        row for row in valued_positions(connection)
        if row["account_type"] == AccountType.IKE
    ]
    portfolio_value = sum(float(row["value_pln"]) for row in positions)
    gain = sum(float(row["unrealized_pln"]) for row in positions)

    deposits = connection.execute(
        """
        SELECT COALESCE(SUM(amount),0) AS total
        FROM cash_operations
        WHERE account_type=?
          AND operation_type='Deposit'
          AND substr(operation_time,1,4)=?
        """,
        (AccountType.IKE, str(year)),
    ).fetchone()["total"]

    withdrawals = connection.execute(
        """
        SELECT COALESCE(SUM(ABS(amount)),0) AS total
        FROM cash_operations
        WHERE account_type=?
          AND operation_type='Withdrawal'
          AND substr(operation_time,1,4)=?
        """,
        (AccountType.IKE, str(year)),
    ).fetchone()["total"]

    net_deposits = float(deposits or 0) - float(withdrawals or 0)
    annual_limit = float(settings["annual_limit"])
    remaining_limit = max(0.0, annual_limit - max(0.0, net_deposits))
    used_pct = (
        max(0.0, net_deposits) / annual_limit * 100
        if annual_limit > 0 else 0.0
    )

    return {
        "year": year,
        "annual_limit": annual_limit,
        "net_deposits": net_deposits,
        "remaining_limit": remaining_limit,
        "used_pct": used_pct,
        "portfolio_value": portfolio_value,
        "gain": gain,
        "position_count": len(positions),
        "positions": positions,
        "target_cash_reserve_pct": settings["target_cash_reserve_pct"],
    }
