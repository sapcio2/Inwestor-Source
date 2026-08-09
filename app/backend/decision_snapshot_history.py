from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Mapping

from app.backend.decision_snapshot import compare_decision_snapshots

_TABLE = "decision_snapshot_history"


def ensure_decision_snapshot_history(connection: sqlite3.Connection) -> None:
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market TEXT NOT NULL,
            ticker TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            snapshot_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(market, ticker, fingerprint)
        )
        """
    )
    connection.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_instrument ON {_TABLE}(market, ticker, id DESC)"
    )
    connection.commit()


def _normalize_instrument(market: str, ticker: str) -> tuple[str, str]:
    return str(market or "").strip().upper(), str(ticker or "").strip().upper()


def _decode(raw: str) -> dict[str, Any] | None:
    try:
        value = json.loads(raw)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def decision_snapshot_history(
    connection: sqlite3.Connection, *, market: str, ticker: str, limit: int = 20
) -> list[dict[str, Any]]:
    ensure_decision_snapshot_history(connection)
    market, ticker = _normalize_instrument(market, ticker)
    rows = connection.execute(
        f"""
        SELECT id, fingerprint, snapshot_json, created_at
        FROM {_TABLE}
        WHERE market = ? AND ticker = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (market, ticker, max(1, min(200, int(limit or 20)))),
    ).fetchall()
    result: list[dict[str, Any]] = []
    for row in rows:
        snapshot = _decode(row[2])
        if snapshot is None:
            continue
        result.append({
            "id": int(row[0]),
            "fingerprint": str(row[1]),
            "created_at": str(row[3]),
            "snapshot": snapshot,
        })
    return result


def persist_and_compare_decision_snapshot(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    snapshot: Mapping[str, Any],
) -> dict[str, Any]:
    """Persist a changed snapshot and compare it with the previous distinct state.

    Identical fingerprints are not duplicated. The first observation becomes the
    baseline and therefore reports NO_BASELINE. Subsequent distinct snapshots are
    compared against the immediately preceding persisted state.
    """
    ensure_decision_snapshot_history(connection)
    market, ticker = _normalize_instrument(market, ticker)
    current = dict(snapshot)
    fingerprint = str(current.get("decision_snapshot_fingerprint") or "").strip()
    if not market or not ticker or not fingerprint:
        comparison = compare_decision_snapshots(None, current)
        return {**comparison, "decision_snapshot_persisted": False, "decision_snapshot_history_count": 0,
                "decision_snapshot_baseline_at": None}

    rows = decision_snapshot_history(connection, market=market, ticker=ticker, limit=2)
    latest = rows[0] if rows else None

    if latest and latest["fingerprint"] == fingerprint:
        comparison = compare_decision_snapshots(latest["snapshot"], current)
        return {
            **comparison,
            "decision_snapshot_persisted": False,
            "decision_snapshot_history_count": len(decision_snapshot_history(connection, market=market, ticker=ticker, limit=200)),
            "decision_snapshot_baseline_at": latest["created_at"],
        }

    previous = latest["snapshot"] if latest else None
    baseline_at = latest["created_at"] if latest else None
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    raw = json.dumps(current, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    connection.execute(
        f"INSERT OR IGNORE INTO {_TABLE}(market, ticker, fingerprint, snapshot_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (market, ticker, fingerprint, raw, created_at),
    )
    connection.commit()
    comparison = compare_decision_snapshots(previous, current)
    count = connection.execute(
        f"SELECT COUNT(*) FROM {_TABLE} WHERE market = ? AND ticker = ?", (market, ticker)
    ).fetchone()[0]
    return {
        **comparison,
        "decision_snapshot_persisted": True,
        "decision_snapshot_history_count": int(count),
        "decision_snapshot_baseline_at": baseline_at,
    }


__all__ = [
    "ensure_decision_snapshot_history",
    "decision_snapshot_history",
    "persist_and_compare_decision_snapshot",
]
