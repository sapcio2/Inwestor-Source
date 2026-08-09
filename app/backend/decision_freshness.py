from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _parse_timestamp(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _age_hours(value: Any, *, now: datetime) -> float | None:
    parsed = _parse_timestamp(value)
    if parsed is None:
        return None
    return max(0.0, (now - parsed).total_seconds() / 3600.0)


def evaluate_decision_freshness(
    *,
    quote_time: Any = None,
    fundamentals_updated_at: Any = None,
    fair_value_created_at: Any = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate data recency without changing the investment decision.

    Thresholds deliberately allow weekends/holidays for market quotes and
    slower refresh cycles for fundamental/valuation data.
    """
    now_utc = now or datetime.now(timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    else:
        now_utc = now_utc.astimezone(timezone.utc)

    specs = (
        ("MARKET", "Notowanie", quote_time, 72.0, 168.0),
        ("FUNDAMENTALS", "Fundamenty", fundamentals_updated_at, 24.0 * 45.0, 24.0 * 120.0),
        ("FAIR_VALUE", "Fair Value", fair_value_created_at, 24.0 * 45.0, 24.0 * 120.0),
    )

    sources: list[dict[str, Any]] = []
    stale: list[str] = []
    aging: list[str] = []
    missing: list[str] = []

    for kind, label, timestamp, fresh_hours, stale_hours in specs:
        age = _age_hours(timestamp, now=now_utc)
        if age is None:
            status = "UNKNOWN"
            missing.append(label)
        elif age <= fresh_hours:
            status = "FRESH"
        elif age <= stale_hours:
            status = "AGING"
            aging.append(label)
        else:
            status = "STALE"
            stale.append(label)
        sources.append({
            "kind": kind,
            "label": label,
            "timestamp": str(timestamp or ""),
            "age_hours": round(age, 1) if age is not None else None,
            "status": status,
        })

    if stale:
        status = "STALE"
        label = "DANE NIEAKTUALNE"
        summary = "Odśwież przed decyzją: " + ", ".join(stale) + "."
        recheck = True
    elif aging:
        status = "AGING"
        label = "DANE STARZEJĄ SIĘ"
        summary = "Warto odświeżyć: " + ", ".join(aging) + "."
        recheck = False
    elif missing:
        status = "PARTIAL"
        label = "NIEPEŁNA ŚWIEŻOŚĆ"
        summary = "Brak znacznika czasu dla: " + ", ".join(missing) + "."
        recheck = False
    else:
        status = "FRESH"
        label = "DANE ŚWIEŻE"
        summary = "Notowanie, fundamenty i Fair Value mieszczą się w bezpiecznych oknach świeżości."
        recheck = False

    return {
        "decision_freshness_status": status,
        "decision_freshness_label": label,
        "decision_freshness_summary": summary,
        "decision_freshness_recheck_required": recheck,
        "decision_freshness_sources": sources,
    }
