from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
from typing import Any

_ALLOWED_METRICS = {
    "revenue",
    "ebitda",
    "ebit",
    "net_income",
    "eps",
    "operating_cash_flow",
    "free_cash_flow",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ensure_table(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS report_metric_overrides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            event_date TEXT NOT NULL,
            period_end TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            currency TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT 'OFFICIAL_REPORT',
            source_url TEXT NOT NULL DEFAULT '',
            source_published_at TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            verified_at TEXT NOT NULL,
            UNIQUE(ticker, event_date, period_end, metric)
        )
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_report_metric_overrides_lookup
        ON report_metric_overrides(ticker, event_date, period_end)
        """
    )


def save_report_metric_override(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    event_date: str,
    period_end: str,
    metric: str,
    value: float,
    currency: str = "",
    source: str = "OFFICIAL_REPORT",
    source_url: str = "",
    source_published_at: str = "",
    notes: str = "",
) -> dict[str, Any]:
    _ensure_table(connection)

    ticker = str(ticker or "").strip().upper()
    event_date = str(event_date or "").strip()
    period_end = str(period_end or "").strip()
    metric = str(metric or "").strip().lower()

    if not ticker or not event_date or not period_end:
        raise ValueError("ticker, event_date and period_end are required")
    if metric not in _ALLOWED_METRICS:
        raise ValueError(f"unsupported report metric override: {metric}")

    verified_at = _now()
    connection.execute(
        """
        INSERT INTO report_metric_overrides(
            ticker, event_date, period_end, metric, value, currency,
            source, source_url, source_published_at, notes, verified_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(ticker,event_date,period_end,metric) DO UPDATE SET
            value=excluded.value,
            currency=excluded.currency,
            source=excluded.source,
            source_url=excluded.source_url,
            source_published_at=excluded.source_published_at,
            notes=excluded.notes,
            verified_at=excluded.verified_at
        """,
        (
            ticker,
            event_date,
            period_end,
            metric,
            float(value),
            str(currency or "").strip().upper(),
            str(source or "OFFICIAL_REPORT").strip(),
            str(source_url or "").strip(),
            str(source_published_at or "").strip(),
            str(notes or "").strip(),
            verified_at,
        ),
    )
    connection.commit()

    row = connection.execute(
        """
        SELECT ticker,event_date,period_end,metric,value,currency,source,
               source_url,source_published_at,notes,verified_at
        FROM report_metric_overrides
        WHERE ticker=? AND event_date=? AND period_end=? AND metric=?
        """,
        (ticker, event_date, period_end, metric),
    ).fetchone()
    columns = (
        "ticker", "event_date", "period_end", "metric", "value", "currency",
        "source", "source_url", "source_published_at", "notes", "verified_at",
    )
    return dict(zip(columns, row))


def get_report_metric_overrides(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    event_date: str,
    period_end: str,
) -> dict[str, Any]:
    _ensure_table(connection)
    rows = connection.execute(
        """
        SELECT ticker,event_date,period_end,metric,value,currency,source,
               source_url,source_published_at,notes,verified_at
        FROM report_metric_overrides
        WHERE UPPER(ticker)=UPPER(?) AND event_date=? AND period_end=?
        ORDER BY metric
        """,
        (ticker, event_date, period_end),
    ).fetchall()
    columns = (
        "ticker", "event_date", "period_end", "metric", "value", "currency",
        "source", "source_url", "source_published_at", "notes", "verified_at",
    )
    items = [dict(zip(columns, row)) for row in rows]
    return {
        "count": len(items),
        "values": {item["metric"]: item["value"] for item in items},
        "items": items,
    }


def apply_report_metric_overrides(
    statement: dict[str, Any],
    overrides: dict[str, Any] | None,
) -> dict[str, Any]:
    result = dict(statement or {})
    payload = overrides or {}
    items = list(payload.get("items") or [])
    values = dict(payload.get("values") or {})

    if not items:
        return result

    base_source = str(result.get("source") or "")
    applied = []
    for item in items:
        metric = str(item.get("metric") or "").strip().lower()
        if metric not in _ALLOWED_METRICS or metric not in values:
            continue
        result[metric] = values[metric]
        applied.append(dict(item))

    if not applied:
        return result

    result["base_source"] = base_source
    result["official_metric_overrides"] = applied
    result["official_metric_override_count"] = len(applied)
    result["has_official_metric_overrides"] = True
    result["data_provenance"] = "OFFICIAL_OVERRIDE_WITH_PROVIDER_FALLBACK"
    return result
