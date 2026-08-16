from __future__ import annotations

from time import monotonic
from typing import Any

from app.services.scanner import (
    get_scan_profile_names,
    load_results,
    run_scan,
    scan_profile_size,
)

_ALLOWED_PERIODS = {"6mo", "1y", "2y", "5y"}


def scanner_profiles(connection=None, *, user_id: int | None = None) -> dict[str, Any]:
    profiles = []
    for name in get_scan_profile_names():
        try:
            size = scan_profile_size(name, connection=connection, user_id=user_id)
        except Exception:
            size = 0
        profiles.append({"name": name, "instrument_count": size})
    return {"profiles": profiles, "periods": sorted(_ALLOWED_PERIODS)}


def scanner_results(connection, *, market: str = "WSZYSTKIE", minimum_score: float = 0,
                    signal: str = "WSZYSTKIE", search: str = "",
                    user_id: int | None = None) -> dict[str, Any]:
    rows = load_results(connection, market=market, minimum_score=minimum_score,
                        signal_filter=signal, search=search)
    items = [dict(row) for row in rows]
    if user_id is not None:
        table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='user_watchlist_settings' LIMIT 1"
        ).fetchone()
        if table is not None:
            allowed={(str(r["market"] or "").strip().upper(),str(r["ticker"] or "").strip().upper())
                     for r in connection.execute("""
                        SELECT w.market,w.ticker FROM watchlist w
                        JOIN user_watchlist_settings s ON s.watchlist_id=w.id AND s.user_id=?
                        WHERE s.enabled=1
                     """,(int(user_id),)).fetchall()}
            items=[x for x in items if (str(x.get("market") or "").strip().upper(),str(x.get("ticker") or "").strip().upper()) in allowed]
    if user_id is None:
        # Legacy/desktop contract: keep the historical cache-derived timestamp.
        latest=max((str(row.get("scan_time") or "") for row in items),default="")
    else:
        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='scanner_run_owners' LIMIT 1"
        ).fetchone()
        if owner_table is None:
            # Compatibility for old isolated test schemas that have not run migrations.
            latest=max((str(row.get("scan_time") or "") for row in items),default="")
        else:
            row = connection.execute(
                """
                SELECT r.scan_time
                FROM scanner_runs r
                JOIN scanner_run_owners o ON o.scanner_run_id=r.id
                WHERE o.user_id=?
                ORDER BY r.scan_time DESC, r.id DESC
                LIMIT 1
                """,
                (int(user_id),),
            ).fetchone()
            latest = str(row["scan_time"] or "") if row is not None else ""
    return {"items":items,"total":len(items),"latest_scan_time":latest}


def scanner_run(connection, *, profile: str, period: str = "1y", user_id: int | None = None) -> dict[str, Any]:
    selected_period = str(period or "1y").strip()
    if selected_period not in _ALLOWED_PERIODS:
        raise ValueError("Nieobsługiwany okres skanowania.")
    started = monotonic()
    result = run_scan(connection, period=selected_period, profile=profile, user_id=user_id)
    return {
        "profile": result["profile"],
        "period": selected_period,
        "scan_time": result["scan_time"],
        "duration_ms": max(0, round((monotonic() - started) * 1000)),
        "total": int(result["total"]),
        "success": int(result["success"]),
        "failed_count": len(result["failed"]),
        "failed": list(result["failed"]),
        "items": list(result["results"]),
    }
