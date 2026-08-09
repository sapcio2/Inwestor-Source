from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Mapping

_TABLE = "decision_recheck_history"


def ensure_decision_recheck_history(connection: sqlite3.Connection) -> None:
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market TEXT NOT NULL,
            ticker TEXT NOT NULL,
            action_code TEXT NOT NULL,
            action_label TEXT NOT NULL,
            changed INTEGER NOT NULL DEFAULT 0,
            before_json TEXT NOT NULL,
            after_json TEXT NOT NULL,
            changes_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_instrument ON {_TABLE}(market, ticker, id DESC)"
    )
    connection.commit()


def _instrument(market: str, ticker: str) -> tuple[str, str]:
    return str(market or "").strip().upper(), str(ticker or "").strip().upper()


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _decode(raw: str, fallback: Any) -> Any:
    try:
        return json.loads(raw)
    except (TypeError, ValueError, json.JSONDecodeError):
        return fallback


def record_decision_recheck(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    action_code: str,
    action_label: str,
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    changed: bool,
    changes: list[str],
) -> dict[str, Any]:
    ensure_decision_recheck_history(connection)
    market, ticker = _instrument(market, ticker)
    if not market or not ticker:
        raise ValueError("market and ticker are required")
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cursor = connection.execute(
        f"""
        INSERT INTO {_TABLE}(
            market, ticker, action_code, action_label, changed,
            before_json, after_json, changes_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            market,
            ticker,
            str(action_code or "REFRESH").strip().upper(),
            str(action_label or "Odśwież dane").strip(),
            1 if changed else 0,
            _json(dict(before)),
            _json(dict(after)),
            _json(list(changes or [])),
            created_at,
        ),
    )
    connection.commit()
    return {
        "id": int(cursor.lastrowid),
        "market": market,
        "ticker": ticker,
        "action_code": str(action_code or "REFRESH").strip().upper(),
        "action_label": str(action_label or "Odśwież dane").strip(),
        "changed": bool(changed),
        "before": dict(before),
        "after": dict(after),
        "changes": list(changes or []),
        "created_at": created_at,
    }


def decision_recheck_history(
    connection: sqlite3.Connection, *, market: str, ticker: str, limit: int = 20
) -> list[dict[str, Any]]:
    ensure_decision_recheck_history(connection)
    market, ticker = _instrument(market, ticker)
    rows = connection.execute(
        f"""
        SELECT id, action_code, action_label, changed,
               before_json, after_json, changes_json, created_at
        FROM {_TABLE}
        WHERE market = ? AND ticker = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (market, ticker, max(1, min(100, int(limit or 20)))),
    ).fetchall()
    return [
        {
            "id": int(row[0]),
            "action_code": str(row[1]),
            "action_label": str(row[2]),
            "changed": bool(row[3]),
            "before": _decode(row[4], {}),
            "after": _decode(row[5], {}),
            "changes": _decode(row[6], []),
            "created_at": str(row[7]),
        }
        for row in rows
    ]


__all__ = ["ensure_decision_recheck_history", "record_decision_recheck", "decision_recheck_history"]
