from __future__ import annotations

import sqlite3
from typing import Any


def safe_float(value: Any, default: float = 0.0) -> float:
    """Bezpiecznie konwertuje wartość na float."""
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def fetch_one(
    connection: sqlite3.Connection,
    sql: str,
    params: tuple[Any, ...] = (),
):
    """Pobiera pojedynczy rekord, zwracając None przy braku tabeli lub kolumny."""
    try:
        return connection.execute(sql, params).fetchone()
    except sqlite3.OperationalError:
        return None
