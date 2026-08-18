from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
from typing import Any

from app.services.historical_prices import (
    ensure_price_history_table,
    sync_instrument_history,
)

SUPPORTED_MARKETS = {"GPW", "USA"}
INITIAL_PERIOD = "5y"
INCREMENTAL_PERIOD = "1y"


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
        (str(table),),
    ).fetchone()
    return row is not None


def _normal(value: Any) -> str:
    return str(value or "").strip().upper()


def _table_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    if not _table_exists(connection, table):
        return set()
    return {
        str(row[1])
        for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
    }


def historical_price_targets(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """Return a global, deduplicated public-data universe.

    Ownership is used only to decide whether an instrument is needed.  User IDs,
    account numbers and private watchlist fields are never returned.
    """
    targets: dict[tuple[str, str], dict[str, Any]] = {}

    # Active positions across all owners.  A ticker is needed when at least one
    # user still has a positive net position.
    if (
        _table_exists(connection, "trades")
        and _table_exists(connection, "trade_owners")
        and _table_exists(connection, "instruments")
    ):
        rows = connection.execute(
            """
            SELECT
                UPPER(TRIM(i.market)) AS market,
                UPPER(TRIM(p.ticker)) AS ticker
            FROM (
                SELECT
                    o.user_id AS user_id,
                    t.ticker AS ticker,
                    SUM(
                        CASE
                            WHEN UPPER(t.side)='BUY' THEN t.quantity
                            ELSE -t.quantity
                        END
                    ) AS net_qty
                FROM trades t
                JOIN trade_owners o ON o.trade_id=t.id
                GROUP BY o.user_id, t.ticker
                HAVING net_qty > 0.000001
            ) p
            JOIN instruments i ON i.ticker=p.ticker
            WHERE UPPER(TRIM(COALESCE(i.market,''))) IN ('GPW','USA')
            """
        ).fetchall()
        for row in rows:
            market, ticker = _normal(row[0]), _normal(row[1])
            if not market or not ticker:
                continue
            key = (market, ticker)
            item = targets.setdefault(
                key,
                {"market": market, "ticker": ticker, "sources": []},
            )
            if "PORTFOLIO" not in item["sources"]:
                item["sources"].append("PORTFOLIO")

    # RC1.17.0e FIX1/FIX2:
    # Outside active portfolios synchronize only WIG20 and mWIG40.
    # Group metadata is schema-dependent, so detect available columns first.
    if (
        _table_exists(connection, "watchlist")
        and _table_exists(connection, "user_watchlist_settings")
    ):
        watchlist_columns = _table_columns(connection, "watchlist")
        settings_columns = _table_columns(
            connection, "user_watchlist_settings"
        )

        group_expr = None
        if "group_name" in settings_columns and "group_name" in watchlist_columns:
            group_expr = """
                UPPER(
                    TRIM(
                        COALESCE(
                            NULLIF(TRIM(COALESCE(s.group_name,'')), ''),
                            COALESCE(w.group_name,'')
                        )
                    )
                )
            """
        elif "group_name" in settings_columns:
            group_expr = "UPPER(TRIM(COALESCE(s.group_name,'')))"
        elif "group_name" in watchlist_columns:
            group_expr = "UPPER(TRIM(COALESCE(w.group_name,'')))"

        # A legacy/minimal schema without group metadata cannot safely tell
        # WIG20/mWIG40 from a broad imported catalogue. Do not fall back to
        # every Watchlist row; active portfolio targets still remain.
        if group_expr is not None:
            rows = connection.execute(
                f"""
                SELECT DISTINCT
                    UPPER(TRIM(w.market)) AS market,
                    UPPER(TRIM(w.ticker)) AS ticker,
                    {group_expr} AS effective_group
                FROM watchlist w
                JOIN user_watchlist_settings s ON s.watchlist_id=w.id
                WHERE COALESCE(s.enabled,0)=1
                  AND UPPER(TRIM(COALESCE(w.market,'')))='GPW'
                  AND TRIM(COALESCE(w.ticker,''))<>''
                  AND {group_expr} IN ('WIG20','MWIG40')
                """
            ).fetchall()

            for row in rows:
                market, ticker = _normal(row[0]), _normal(row[1])
                group_name = _normal(row[2])
                if not market or not ticker:
                    continue
                key = (market, ticker)
                item = targets.setdefault(
                    key,
                    {"market": market, "ticker": ticker, "sources": []},
                )
                source = f"INDEX:{group_name}"
                if source not in item["sources"]:
                    item["sources"].append(source)

    result = list(targets.values())
    for item in result:
        item["sources"] = sorted(item["sources"])
    result.sort(key=lambda item: (item["market"], item["ticker"]))
    return result


def _history_state(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    ensure_price_history_table(connection)
    row = connection.execute(
        """
        SELECT
            COUNT(*) AS row_count,
            MIN(price_date) AS first_date,
            MAX(price_date) AS last_date,
            MAX(updated_at) AS last_sync
        FROM instrument_price_history
        WHERE UPPER(market)=? AND UPPER(ticker)=?
        """,
        (_normal(market), _normal(ticker)),
    ).fetchone()
    if row is None:
        return {
            "row_count": 0,
            "first_date": "",
            "last_date": "",
            "last_sync": "",
        }
    return {
        "row_count": int(row[0] or 0),
        "first_date": str(row[1] or ""),
        "last_date": str(row[2] or ""),
        "last_sync": str(row[3] or ""),
    }


def _synced_today(last_sync: str, now: datetime) -> bool:
    value = str(last_sync or "").strip()
    return bool(value) and value[:10] == now.date().isoformat()


def update_instrument_histories_incremental(
    connection: sqlite3.Connection,
    *,
    now: datetime | None = None,
    initial_period: str = INITIAL_PERIOD,
    incremental_period: str = INCREMENTAL_PERIOD,
) -> dict[str, Any]:
    """Synchronize public history required by portfolio/watchlist instruments.

    New instruments get a long initial history. Existing instruments receive a
    lighter refresh. A successful or attempted sync is not repeated on the same
    UTC day when the local table already carries today's updated_at.
    """
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    current = current.astimezone(timezone.utc)

    targets = historical_price_targets(connection)
    summary: dict[str, Any] = {
        "status": "success",
        "targets": len(targets),
        "synced": 0,
        "skipped_current": 0,
        "failed": 0,
        "initial_5y": 0,
        "incremental_1y": 0,
        "fetched_rows": 0,
        "upserted_rows": 0,
        "new_rows": 0,
        "errors": [],
    }

    for target in targets:
        market = target["market"]
        ticker = target["ticker"]
        before = _history_state(connection, market=market, ticker=ticker)

        if before["row_count"] > 0 and _synced_today(before["last_sync"], current):
            summary["skipped_current"] += 1
            continue

        period = initial_period if before["row_count"] == 0 else incremental_period
        if before["row_count"] == 0:
            summary["initial_5y"] += 1
        else:
            summary["incremental_1y"] += 1

        try:
            result = sync_instrument_history(
                connection,
                ticker=ticker,
                market=market,
                period=period,
            )
            fetched = int(result.get("fetched_count") or 0)
            upserted = int(result.get("saved_count") or 0)
            if fetched <= 0:
                raise RuntimeError("provider returned no historical price data")

            after = _history_state(connection, market=market, ticker=ticker)
            summary["synced"] += 1
            summary["fetched_rows"] += fetched
            summary["upserted_rows"] += upserted
            summary["new_rows"] += max(
                0,
                int(after["row_count"]) - int(before["row_count"]),
            )
        except Exception as exc:
            summary["failed"] += 1
            summary["errors"].append(
                {
                    "market": market,
                    "ticker": ticker,
                    "error": str(exc),
                }
            )

    if summary["failed"]:
        summary["status"] = (
            "failed"
            if summary["targets"] > 0 and summary["failed"] == summary["targets"]
            else "partial"
        )

    return summary
