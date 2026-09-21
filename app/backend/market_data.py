from __future__ import annotations

from datetime import datetime
import json
from time import monotonic
from typing import Any

from app.market.quotes import load_quote_targets, refresh_all

_ALLOWED_SCOPES = {"ALL", "GPW", "USA"}


def normalize_scope(scope: str) -> str:
    normalized = str(scope or "ALL").strip().upper()
    if normalized not in _ALLOWED_SCOPES:
        raise ValueError("Nieobsługiwany zakres aktualizacji notowań.")
    return normalized


def market_data_status(connection) -> dict[str, Any]:
    quote_row = connection.execute(
        """
        SELECT COUNT(*) AS quote_count, MAX(quote_time) AS last_quote_time
        FROM quotes
        """
    ).fetchone()
    fx_row = connection.execute(
        """
        SELECT COUNT(*) AS fx_count, MAX(quote_time) AS last_fx_time
        FROM fx_rates
        """
    ).fetchone()
    target_rows = load_quote_targets(connection)
    by_market: dict[str, int] = {}
    for row in target_rows:
        market = str(row["market"] or "NIEZNANY").strip().upper() or "NIEZNANY"
        by_market[market] = by_market.get(market, 0) + 1

    return {
        "target_count": len(target_rows),
        "quote_count": int(quote_row["quote_count"] or 0),
        "fx_count": int(fx_row["fx_count"] or 0),
        "last_quote_time": str(quote_row["last_quote_time"] or ""),
        "last_fx_time": str(fx_row["last_fx_time"] or ""),
        "targets_by_market": [
            {"market": market, "count": count}
            for market, count in sorted(by_market.items())
        ],
    }


def list_market_quotes(connection) -> dict[str, Any]:
    canonical_exists = connection.execute(
        """
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='market_quotes'
        """
    ).fetchone()

    canonical_count = 0
    if canonical_exists:
        canonical_count = int(
            connection.execute(
                "SELECT COUNT(*) FROM market_quotes"
            ).fetchone()[0]
        )

    if canonical_count:
        rows = connection.execute(
            """
            SELECT
                q.ticker,
                q.provider_ticker,
                q.quote_time,
                q.price,
                q.currency,
                q.source,
                COALESCE(
                    (
                        SELECT w.name
                        FROM watchlist w
                        WHERE UPPER(w.market)=UPPER(q.market)
                          AND UPPER(w.ticker)=UPPER(q.ticker)
                        ORDER BY w.id
                        LIMIT 1
                    ),
                    (
                        SELECT i.name
                        FROM instruments i
                        WHERE UPPER(i.market)=UPPER(q.market)
                          AND UPPER(i.ticker)=UPPER(q.ticker)
                        LIMIT 1
                    ),
                    ''
                ) AS name,
                UPPER(q.market) AS market
            FROM market_quotes q
            ORDER BY UPPER(q.ticker), UPPER(q.market), q.ticker
            """
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT
                q.ticker,
                q.provider_ticker,
                q.quote_time,
                q.price,
                q.currency,
                q.source,
                COALESCE(i.name, '') AS name,
                CASE
                    WHEN TRIM(COALESCE(i.market, '')) <> ''
                        THEN UPPER(TRIM(i.market))
                    WHEN UPPER(TRIM(COALESCE(q.provider_ticker, ''))) LIKE '%.WA'
                        THEN 'GPW'
                    WHEN UPPER(TRIM(COALESCE(q.currency, ''))) = 'USD'
                        THEN 'USA'
                    ELSE ''
                END AS market
            FROM quotes q
            LEFT JOIN instruments i
              ON UPPER(i.ticker) = UPPER(q.ticker)
            ORDER BY UPPER(q.ticker), q.ticker
            """
        ).fetchall()

    items = [dict(row) for row in rows]
    return {
        "total": len(items),
        "items": items,
    }

def _record_market_refresh_run(connection, payload: dict[str, Any]) -> None:
    """Persist completed real market refreshes, manual or scheduled."""
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS market_refresh_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scope TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL,
            status TEXT NOT NULL,
            targets INTEGER DEFAULT 0,
            updated INTEGER DEFAULT 0,
            failed_count INTEGER DEFAULT 0,
            duration_ms INTEGER DEFAULT 0,
            error TEXT DEFAULT '',
            failed_details TEXT DEFAULT '[]'
        )
        """
    )
    columns = {str(row[1]) for row in connection.execute("PRAGMA table_info(market_refresh_runs)").fetchall()}
    if "failed_details" not in columns:
        connection.execute("ALTER TABLE market_refresh_runs ADD COLUMN failed_details TEXT DEFAULT '[]'")
    connection.execute(
        """
        INSERT INTO market_refresh_runs(
            scope, started_at, finished_at, status,
            targets, updated, failed_count, duration_ms, error, failed_details
        )
        VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (
            str(payload.get("scope") or "ALL"),
            str(payload.get("started_at") or ""),
            str(payload.get("finished_at") or ""),
            str(payload.get("status") or "UNKNOWN"),
            int(payload.get("targets", 0) or 0),
            int(payload.get("updated", 0) or 0),
            int(payload.get("failed_count", 0) or 0),
            int(payload.get("duration_ms", 0) or 0),
            str(payload.get("error") or ""),
            json.dumps([str(item) for item in list(payload.get("failed") or [])], ensure_ascii=False),
        ),
    )
    connection.commit()


def refresh_market_data(connection, *, scope: str = "ALL") -> dict[str, Any]:
    selected_scope = normalize_scope(scope)
    started_at = datetime.now().isoformat(timespec="seconds")
    started = monotonic()

    result = refresh_all(
        connection,
        market=None if selected_scope == "ALL" else selected_scope,
    )

    finished_at = datetime.now().isoformat(timespec="seconds")
    failed = list(result.get("failed", []))
    payload = {
        "scope": selected_scope,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_ms": max(0, round((monotonic() - started) * 1000)),
        "targets": int(result.get("targets", 0)),
        "updated": int(result.get("updated", 0)),
        "failed_count": len(failed),
        "failed": failed,
        "manual_snapshots": int(result.get("manual_snapshots", 0)),
        "status": "PARTIAL" if failed else "SUCCESS",
        "error": "",
    }
    _record_market_refresh_run(connection, payload)
    return payload
