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


def scanner_profiles() -> dict[str, Any]:
    profiles = []
    for name in get_scan_profile_names():
        try:
            size = scan_profile_size(name)
        except Exception:
            size = 0
        profiles.append({"name": name, "instrument_count": size})
    return {"profiles": profiles, "periods": sorted(_ALLOWED_PERIODS)}


def scanner_results(connection, *, market: str = "WSZYSTKIE", minimum_score: float = 0,
                    signal: str = "WSZYSTKIE", search: str = "") -> dict[str, Any]:
    rows = load_results(connection, market=market, minimum_score=minimum_score,
                        signal_filter=signal, search=search)
    items = [dict(row) for row in rows]
    latest = max((str(row.get("scan_time") or "") for row in items), default="")
    return {"items": items, "total": len(items), "latest_scan_time": latest}


def scanner_run(connection, *, profile: str, period: str = "1y") -> dict[str, Any]:
    selected_period = str(period or "1y").strip()
    if selected_period not in _ALLOWED_PERIODS:
        raise ValueError("Nieobsługiwany okres skanowania.")
    started = monotonic()
    result = run_scan(connection, period=selected_period, profile=profile)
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
