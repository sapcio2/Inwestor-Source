from __future__ import annotations

from datetime import date, datetime
import json
import math
import sqlite3
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

from app.portfolio.positions import valued_positions


BENCHMARKS = {
    "WIG": "WIG.WA",
    "WIG20": "WIG20.WA",
    "mWIG40": "MWIG40.WA",
    "sWIG80": "SWIG80.WA",
    "S&P 500": "^GSPC",
}



def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def current_portfolio_snapshot(
    connection: sqlite3.Connection,
    user_id: int | None = None,
) -> dict[str, Any]:
    positions = valued_positions(connection, user_id=user_id)
    total_value = sum(_float(row["value_pln"]) for row in positions)
    total_gain = sum(_float(row["unrealized_pln"]) for row in positions)

    accounts: dict[tuple[str, str], dict[str, float]] = {}
    for row in positions:
        key = (row["account_type"], row["account_number"])
        item = accounts.setdefault(
            key,
            {"value": 0.0, "gain": 0.0, "positions": 0},
        )
        item["value"] += _float(row["value_pln"])
        item["gain"] += _float(row["unrealized_pln"])
        item["positions"] += 1

    return {
        "snapshot_time": datetime.now().isoformat(timespec="seconds"),
        "snapshot_date": date.today().isoformat(),
        "total_value": total_value,
        "total_gain": total_gain,
        "position_count": len(positions),
        "accounts": [
            {
                "account_type": key[0],
                "account_number": key[1],
                **value,
            }
            for key, value in accounts.items()
        ],
    }



def _ensure_user_performance_snapshot_schema(
    connection: sqlite3.Connection,
) -> None:
    """Create the private Web performance history table when needed."""
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS user_portfolio_performance_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            snapshot_time TEXT NOT NULL,
            snapshot_date TEXT NOT NULL,
            total_value_pln REAL NOT NULL DEFAULT 0,
            total_gain_pln REAL NOT NULL DEFAULT 0,
            position_count INTEGER NOT NULL DEFAULT 0,
            accounts_json TEXT NOT NULL DEFAULT '[]',
            UNIQUE(user_id, snapshot_date),
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        )
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_user_performance_snapshot_user_date
        ON user_portfolio_performance_snapshots(user_id, snapshot_date)
        """
    )


def save_user_daily_snapshot(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    snapshot: dict[str, Any] | None = None,
) -> int:
    _ensure_user_performance_snapshot_schema(connection)
    snapshot = snapshot or current_portfolio_snapshot(
        connection,
        user_id=int(user_id),
    )
    connection.execute(
        """
        INSERT INTO user_portfolio_performance_snapshots(
            user_id,snapshot_time,snapshot_date,total_value_pln,total_gain_pln,
            position_count,accounts_json
        ) VALUES(?,?,?,?,?,?,?)
        ON CONFLICT(user_id,snapshot_date) DO UPDATE SET
            snapshot_time=excluded.snapshot_time,
            total_value_pln=excluded.total_value_pln,
            total_gain_pln=excluded.total_gain_pln,
            position_count=excluded.position_count,
            accounts_json=excluded.accounts_json
        """,
        (
            int(user_id),
            snapshot["snapshot_time"],
            snapshot["snapshot_date"],
            snapshot["total_value"],
            snapshot["total_gain"],
            snapshot["position_count"],
            json.dumps(snapshot["accounts"], ensure_ascii=False),
        ),
    )
    row = connection.execute(
        """
        SELECT id
        FROM user_portfolio_performance_snapshots
        WHERE user_id=? AND snapshot_date=?
        """,
        (int(user_id), snapshot["snapshot_date"]),
    ).fetchone()
    connection.commit()
    return int(row["id"] if hasattr(row, "keys") else row[0])


def user_snapshot_frame(
    connection: sqlite3.Connection,
    *,
    user_id: int,
) -> pd.DataFrame:
    _ensure_user_performance_snapshot_schema(connection)
    rows = connection.execute(
        """
        SELECT snapshot_date,total_value_pln,total_gain_pln,position_count
        FROM user_portfolio_performance_snapshots
        WHERE user_id=?
        ORDER BY snapshot_date
        """,
        (int(user_id),),
    ).fetchall()
    if not rows:
        return pd.DataFrame(
            columns=["value", "gain", "position_count"],
            index=pd.DatetimeIndex([], name="date"),
        )
    frame = pd.DataFrame([dict(row) for row in rows])
    frame["date"] = pd.to_datetime(frame["snapshot_date"])
    frame = frame.set_index("date").sort_index()
    frame = frame.rename(
        columns={
            "total_value_pln": "value",
            "total_gain_pln": "gain",
        }
    )
    return frame[["value", "gain", "position_count"]]


def save_daily_snapshot(
    connection: sqlite3.Connection,
    snapshot: dict[str, Any] | None = None,
) -> int:
    snapshot = snapshot or current_portfolio_snapshot(connection)
    cursor = connection.execute(
        """
        INSERT INTO portfolio_performance_snapshots(
            snapshot_time,snapshot_date,total_value_pln,total_gain_pln,
            position_count,accounts_json
        ) VALUES(?,?,?,?,?,?)
        ON CONFLICT(snapshot_date) DO UPDATE SET
            snapshot_time=excluded.snapshot_time,
            total_value_pln=excluded.total_value_pln,
            total_gain_pln=excluded.total_gain_pln,
            position_count=excluded.position_count,
            accounts_json=excluded.accounts_json
        """,
        (
            snapshot["snapshot_time"],
            snapshot["snapshot_date"],
            snapshot["total_value"],
            snapshot["total_gain"],
            snapshot["position_count"],
            json.dumps(snapshot["accounts"], ensure_ascii=False),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid or 0)


def snapshot_frame(connection: sqlite3.Connection) -> pd.DataFrame:
    rows = connection.execute(
        """
        SELECT snapshot_date,total_value_pln,total_gain_pln,position_count
        FROM portfolio_performance_snapshots
        ORDER BY snapshot_date
        """
    ).fetchall()
    if not rows:
        return pd.DataFrame(
            columns=["value", "gain", "position_count"],
            index=pd.DatetimeIndex([], name="date"),
        )
    frame = pd.DataFrame([dict(row) for row in rows])
    frame["date"] = pd.to_datetime(frame["snapshot_date"])
    frame = frame.set_index("date").sort_index()
    frame = frame.rename(
        columns={
            "total_value_pln": "value",
            "total_gain_pln": "gain",
        }
    )
    return frame[["value", "gain", "position_count"]]


def _cash_flow_rows(
    connection: sqlite3.Connection,
    user_id: int | None = None,
):
    if user_id is None:
        return connection.execute(
            """
            SELECT operation_time,operation_type,amount,currency
            FROM cash_operations
            WHERE operation_type IN ('Deposit','Withdrawal')
            ORDER BY operation_time
            """
        ).fetchall()
    return connection.execute(
        """
        SELECT c.operation_time,c.operation_type,c.amount,c.currency
        FROM cash_operations c
        JOIN cash_operation_owners o ON o.cash_operation_id=c.id AND o.user_id=?
        WHERE c.operation_type IN ('Deposit','Withdrawal')
        ORDER BY c.operation_time
        """,
        (int(user_id),),
    ).fetchall()


def _fx_map(connection: sqlite3.Connection) -> dict[str, float]:
    rates = {"PLN": 1.0}
    for row in connection.execute("SELECT pair,rate FROM fx_rates").fetchall():
        if row["pair"] == "USDPLN":
            rates["USD"] = _float(row["rate"])
        elif row["pair"] == "EURPLN":
            rates["EUR"] = _float(row["rate"])
    return rates


def cash_flows_pln(
    connection: sqlite3.Connection,
    user_id: int | None = None,
) -> list[tuple[date, float]]:
    rates = _fx_map(connection)
    flows = []
    for row in _cash_flow_rows(connection, user_id=user_id):
        try:
            flow_date = datetime.fromisoformat(row["operation_time"]).date()
        except Exception:
            continue
        amount = _float(row["amount"]) * rates.get(row["currency"], 0.0)
        # From investor perspective deposit is negative, withdrawal positive.
        if row["operation_type"] == "Deposit":
            amount = -abs(amount)
        else:
            amount = abs(amount)
        flows.append((flow_date, amount))
    return flows


def xnpv(rate: float, flows: list[tuple[date, float]]) -> float:
    if not flows:
        return 0.0
    base = flows[0][0]
    return sum(
        amount / ((1 + rate) ** ((flow_date - base).days / 365.0))
        for flow_date, amount in flows
    )


def xirr(flows: list[tuple[date, float]]) -> float | None:
    if not flows:
        return None
    values = [amount for _, amount in flows]
    if not any(value < 0 for value in values) or not any(value > 0 for value in values):
        return None

    low, high = -0.9999, 10.0
    low_value = xnpv(low, flows)
    high_value = xnpv(high, flows)

    attempts = 0
    while low_value * high_value > 0 and high < 1_000_000 and attempts < 20:
        high *= 10
        high_value = xnpv(high, flows)
        attempts += 1

    if low_value * high_value > 0:
        return None

    for _ in range(200):
        middle = (low + high) / 2
        value = xnpv(middle, flows)
        if abs(value) < 1e-7:
            return middle
        if low_value * value <= 0:
            high = middle
            high_value = value
        else:
            low = middle
            low_value = value
    return (low + high) / 2


def performance_metrics(
    connection: sqlite3.Connection,
    frame: pd.DataFrame | None = None,
    user_id: int | None = None,
) -> dict[str, Any]:
    if frame is None:
        frame = (
            snapshot_frame(connection)
            if user_id is None
            else user_snapshot_frame(connection, user_id=int(user_id))
        )
    snapshot = current_portfolio_snapshot(connection, user_id=user_id)

    flows = cash_flows_pln(connection, user_id=user_id)
    if snapshot["total_value"] > 0:
        flows_for_xirr = list(flows) + [(date.today(), snapshot["total_value"])]
    else:
        flows_for_xirr = list(flows)
    calculated_xirr = xirr(flows_for_xirr)

    result = {
        "current_value": snapshot["total_value"],
        "current_gain": snapshot["total_gain"],
        "snapshot_count": len(frame),
        "total_return_pct": 0.0,
        "cagr_pct": None,
        "xirr_pct": calculated_xirr * 100 if calculated_xirr is not None else None,
        "max_drawdown_pct": None,
        "volatility_pct": None,
        "sharpe": None,
        "sortino": None,
        "best_month_pct": None,
        "worst_month_pct": None,
        "monthly_returns": [],
    }

    if frame.empty:
        return result

    values = frame["value"].astype(float)
    if len(values) >= 2 and values.iloc[0] > 0:
        result["total_return_pct"] = (values.iloc[-1] / values.iloc[0] - 1) * 100

        days = max(1, (values.index[-1] - values.index[0]).days)
        if days >= 30 and values.iloc[-1] > 0:
            result["cagr_pct"] = (
                (values.iloc[-1] / values.iloc[0]) ** (365.0 / days) - 1
            ) * 100

        rolling_max = values.cummax()
        drawdown = values / rolling_max - 1
        result["max_drawdown_pct"] = float(drawdown.min() * 100)

        returns = values.pct_change().dropna()
        if len(returns) >= 2:
            std = float(returns.std())
            result["volatility_pct"] = std * math.sqrt(252) * 100
            if std > 0:
                result["sharpe"] = float(returns.mean() / std * math.sqrt(252))
            downside = returns[returns < 0]
            if len(downside) >= 2 and float(downside.std()) > 0:
                result["sortino"] = float(
                    returns.mean() / downside.std() * math.sqrt(252)
                )

        monthly = values.resample("ME").last().pct_change().dropna()
        if not monthly.empty:
            result["best_month_pct"] = float(monthly.max() * 100)
            result["worst_month_pct"] = float(monthly.min() * 100)
            result["monthly_returns"] = [
                {
                    "month": index.strftime("%Y-%m"),
                    "return_pct": float(value * 100),
                }
                for index, value in monthly.items()
            ]

    return result


def download_benchmark(
    name: str,
    start_date: str,
    end_date: str | None = None,
) -> pd.Series:
    if name not in BENCHMARKS:
        raise ValueError(f"Nieznany benchmark: {name}")
    end_date = end_date or date.today().isoformat()
    data = yf.download(
        BENCHMARKS[name],
        start=start_date,
        end=end_date,
        auto_adjust=True,
        progress=False,
        threads=False,
    )
    if data.empty:
        raise ValueError(f"Brak danych benchmarku {name}.")
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    close = data["Close"].dropna().astype(float)
    close.name = name
    return close


def save_benchmark_series(
    connection: sqlite3.Connection,
    name: str,
    series: pd.Series,
) -> int:
    count = 0
    for timestamp, value in series.items():
        connection.execute(
            """
            INSERT INTO benchmark_history(
                benchmark_name,provider_ticker,price_date,close_price,updated_at
            ) VALUES(?,?,?,?,?)
            ON CONFLICT(benchmark_name,price_date) DO UPDATE SET
                close_price=excluded.close_price,
                updated_at=excluded.updated_at
            """,
            (
                name,
                BENCHMARKS[name],
                pd.Timestamp(timestamp).date().isoformat(),
                float(value),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        count += 1
    connection.commit()
    return count



def update_benchmarks_incremental(
    connection: sqlite3.Connection,
    *,
    today: date | None = None,
) -> dict[str, Any]:
    """Incrementally refresh public benchmark history for Web/automation."""
    today = today or date.today()
    first_snapshot = connection.execute(
        "SELECT MIN(snapshot_date) AS d FROM user_portfolio_performance_snapshots"
    ).fetchone()
    first_date = (
        date.fromisoformat(first_snapshot["d"])
        if first_snapshot is not None and first_snapshot["d"]
        else None
    )
    if first_date is None:
        return {
            "status": "skipped",
            "reason": "no_private_snapshots",
            "benchmarks": 0,
            "saved": 0,
            "errors": [],
        }

    earliest_needed = first_date - pd.Timedelta(days=10)
    if hasattr(earliest_needed, "date"):
        earliest_needed = earliest_needed.date()
    end_date = (today + pd.Timedelta(days=1))
    if hasattr(end_date, "date"):
        end_date = end_date.date()

    saved = 0
    errors: list[str] = []
    updated = 0

    for name in BENCHMARKS:
        row = connection.execute(
            """
            SELECT MIN(price_date) AS first_date, MAX(price_date) AS last_date
            FROM benchmark_history
            WHERE benchmark_name=?
            """,
            (name,),
        ).fetchone()
        first_existing = date.fromisoformat(row["first_date"]) if row is not None and row["first_date"] else None
        last_existing = date.fromisoformat(row["last_date"]) if row is not None and row["last_date"] else None

        if name == "S&P 500":
            if first_existing is None or first_existing > earliest_needed:
                start = earliest_needed
            elif last_existing is None:
                start = earliest_needed
            else:
                start = max(earliest_needed, last_existing - pd.Timedelta(days=2))
                if hasattr(start, "date"):
                    start = start.date()
        else:
            # GPW benchmark history is forward-only. Yahoo currently does not
            # provide reliable multi-day history for these symbols, while the
            # Stooq CSV endpoint requires browser-side JS verification.
            if last_existing is None:
                start = max(earliest_needed, today - pd.Timedelta(days=3))
                if hasattr(start, "date"):
                    start = start.date()
            else:
                start = last_existing - pd.Timedelta(days=2)
                if hasattr(start, "date"):
                    start = start.date()

        try:
            series = download_benchmark(name, start.isoformat(), end_date.isoformat())
            saved += save_benchmark_series(connection, name, series)
            updated += 1
        except Exception as exc:
            errors.append(f"{name}: {exc}")

    return {
        "status": "ok" if not errors else "partial",
        "benchmarks": updated,
        "saved": saved,
        "errors": errors,
        "first_private_snapshot": first_date.isoformat(),
        "requested_through": today.isoformat(),
    }

def benchmark_frame(connection: sqlite3.Connection, name: str) -> pd.Series:
    rows = connection.execute(
        """
        SELECT price_date,close_price
        FROM benchmark_history
        WHERE benchmark_name=?
        ORDER BY price_date
        """,
        (name,),
    ).fetchall()
    if not rows:
        return pd.Series(dtype=float, name=name)
    series = pd.Series(
        [_float(row["close_price"]) for row in rows],
        index=pd.to_datetime([row["price_date"] for row in rows]),
        name=name,
        dtype=float,
    )
    return series


def normalized_comparison(
    portfolio: pd.DataFrame,
    benchmarks: dict[str, pd.Series],
) -> pd.DataFrame:
    if portfolio.empty:
        return pd.DataFrame()

    result = pd.DataFrame(index=portfolio.index)
    values = portfolio["value"].astype(float)
    result["Portfel"] = values / values.iloc[0] * 100

    for name, series in benchmarks.items():
        if series.empty:
            continue
        expanded_index = series.index.union(result.index).sort_values()
        aligned = series.reindex(expanded_index).ffill().reindex(result.index)
        valid = aligned.dropna()
        if valid.empty or valid.iloc[0] <= 0:
            continue
        result[name] = aligned / float(valid.iloc[0]) * 100
    return result.dropna(how="all")


def benchmark_returns(comparison: pd.DataFrame) -> list[dict[str, Any]]:
    if comparison.empty:
        return []
    rows = []
    for column in comparison.columns:
        values = comparison[column].dropna()
        if len(values) < 2:
            continue
        rows.append(
            {
                "name": column,
                "return_pct": float(values.iloc[-1] / values.iloc[0] - 1) * 100,
            }
        )
    return rows


def _decision_statistics_legacy(connection: sqlite3.Connection) -> dict[str, Any]:
    rows = connection.execute(
        """
        SELECT d.*,q.price AS current_price
        FROM investor_decisions d
        LEFT JOIN quotes q ON q.ticker=d.ticker
        WHERE d.status IN ('WYKONANA','ZAMKNIĘTA')
        ORDER BY d.created_at
        """
    ).fetchall()

    results = []
    for row in rows:
        base = _float(row["execution_price"]) or _float(row["planned_price"])
        current = _float(row["current_price"])
        if base <= 0 or current <= 0:
            continue
        if row["action"] in {"SPRZEDAJ", "REDUKUJ"}:
            return_pct = (base / current - 1) * 100
        else:
            return_pct = (current / base - 1) * 100
        try:
            age_days = (
                date.today() - datetime.fromisoformat(row["created_at"]).date()
            ).days
        except Exception:
            age_days = 0
        results.append(
            {
                "id": row["id"],
                "ticker": row["ticker"],
                "action": row["action"],
                "status": row["status"],
                "age_days": age_days,
                "return_pct": return_pct,
                "score": row["engine_score"],
                "confidence": row["confidence"],
            }
        )

    def group_stats(min_days: int):
        group = [item for item in results if item["age_days"] >= min_days]
        return {
            "count": len(group),
            "success_rate": (
                sum(item["return_pct"] > 0 for item in group) / len(group) * 100
                if group else 0.0
            ),
            "average_return": (
                sum(item["return_pct"] for item in group) / len(group)
                if group else 0.0
            ),
        }

    sorted_results = sorted(results, key=lambda item: item["return_pct"], reverse=True)
    return {
        "count": len(results),
        "positive": sum(item["return_pct"] > 0 for item in results),
        "average_return": (
            sum(item["return_pct"] for item in results) / len(results)
            if results else 0.0
        ),
        "after_7": group_stats(7),
        "after_30": group_stats(30),
        "after_90": group_stats(90),
        "best": sorted_results[:5],
        "worst": list(reversed(sorted_results[-5:])),
        "rows": results,
    }

def _ensure_investor_decision_owners(
    connection: sqlite3.Connection,
) -> None:
    """Create private ownership for legacy investor_decisions."""
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS investor_decision_owners(
            decision_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_investor_decision_owners_user
        ON investor_decision_owners(user_id, decision_id)
        """
    )

    admin_row = None
    try:
        admin_row = connection.execute(
            """
            SELECT id
            FROM users
            WHERE LOWER(COALESCE(role,''))='admin'
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()
    except sqlite3.Error:
        admin_row = None

    if admin_row is None:
        try:
            admin_row = connection.execute(
                "SELECT id FROM users ORDER BY id LIMIT 1"
            ).fetchone()
        except sqlite3.Error:
            admin_row = None

    if admin_row is not None:
        admin_id = int(admin_row[0])
        connection.execute(
            """
            INSERT OR IGNORE INTO investor_decision_owners(decision_id,user_id)
            SELECT d.id, ?
            FROM investor_decisions d
            LEFT JOIN investor_decision_owners o
              ON o.decision_id=d.id
            WHERE o.decision_id IS NULL
            """,
            (admin_id,),
        )
    connection.commit()


def decision_statistics(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
) -> dict[str, Any]:
    """Decision Performance with optional current-user isolation."""
    if user_id is None:
        return _decision_statistics_legacy(connection)

    _ensure_investor_decision_owners(connection)

    scoped = sqlite3.connect(":memory:")
    scoped.row_factory = sqlite3.Row
    try:
        connection.backup(scoped)
        scoped.execute(
            """
            DELETE FROM investor_decisions
            WHERE id NOT IN (
                SELECT decision_id
                FROM investor_decision_owners
                WHERE user_id=?
            )
            """,
            (int(user_id),),
        )
        scoped.commit()
        result = _decision_statistics_legacy(scoped)
    finally:
        scoped.close()

    result = dict(result)
    result["scope"] = "current-user"
    result["user_id"] = int(user_id)
    return result
