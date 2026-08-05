from __future__ import annotations

from datetime import datetime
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
    return {
        "scope": selected_scope,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_ms": max(0, round((monotonic() - started) * 1000)),
        "targets": int(result.get("targets", 0)),
        "updated": int(result.get("updated", 0)),
        "failed_count": len(failed),
        "failed": failed,
        "manual_snapshots": int(result.get("manual_snapshots", 0)),
    }
