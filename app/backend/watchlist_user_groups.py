from __future__ import annotations

import sqlite3
from typing import Any


TABLE_SQL = """
CREATE TABLE IF NOT EXISTS user_watchlist_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, name),
    FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
)
"""


def _normalize_name(value: object) -> str:
    name = " ".join(str(value or "").strip().split())
    if not name:
        raise ValueError("Nazwa grupy nie może być pusta.")
    if len(name) > 80:
        raise ValueError("Nazwa grupy może mieć maksymalnie 80 znaków.")
    return name


def ensure_user_watchlist_groups(connection: sqlite3.Connection) -> None:
    connection.execute(TABLE_SQL)
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_user_watchlist_groups_user "
        "ON user_watchlist_groups(user_id, name)"
    )
    connection.commit()


def _bootstrap_existing(connection: sqlite3.Connection, user_id: int) -> None:
    ensure_user_watchlist_groups(connection)
    rows = connection.execute(
        """
        SELECT DISTINCT TRIM(COALESCE(group_name,'')) AS name
        FROM user_watchlist_settings
        WHERE user_id=? AND TRIM(COALESCE(group_name,''))<>''
        ORDER BY name COLLATE NOCASE
        """,
        (int(user_id),),
    ).fetchall()
    connection.executemany(
        "INSERT OR IGNORE INTO user_watchlist_groups(user_id,name) VALUES(?,?)",
        [(int(user_id), str(row[0]).strip()) for row in rows if str(row[0]).strip()],
    )
    connection.commit()


def list_groups(connection: sqlite3.Connection, user_id: int) -> list[dict[str, Any]]:
    _bootstrap_existing(connection, user_id)
    rows = connection.execute(
        """
        SELECT g.id, g.name, g.created_at,
               COUNT(s.watchlist_id) AS instruments
        FROM user_watchlist_groups g
        LEFT JOIN user_watchlist_settings s
          ON s.user_id=g.user_id
         AND TRIM(COALESCE(s.group_name,'')) = g.name COLLATE NOCASE
        WHERE g.user_id=?
        GROUP BY g.id,g.name,g.created_at
        ORDER BY g.name COLLATE NOCASE
        """,
        (int(user_id),),
    ).fetchall()
    return [
        {
            "id": int(row[0]),
            "name": str(row[1]),
            "instruments": int(row[3] or 0),
            "created_at": str(row[2] or ""),
        }
        for row in rows
    ]


def create_group(connection: sqlite3.Connection, user_id: int, name: object) -> dict[str, Any]:
    selected = _normalize_name(name)
    ensure_user_watchlist_groups(connection)
    try:
        connection.execute(
            "INSERT INTO user_watchlist_groups(user_id,name) VALUES(?,?)",
            (int(user_id), selected),
        )
        connection.commit()
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Grupa „{selected}” już istnieje.") from exc
    return next(item for item in list_groups(connection, user_id) if item["name"].casefold() == selected.casefold())


def rename_group(
    connection: sqlite3.Connection,
    user_id: int,
    old_name: object,
    new_name: object,
) -> dict[str, Any]:
    old_selected = _normalize_name(old_name)
    new_selected = _normalize_name(new_name)
    _bootstrap_existing(connection, user_id)
    row = connection.execute(
        "SELECT id FROM user_watchlist_groups WHERE user_id=? AND name=? COLLATE NOCASE",
        (int(user_id), old_selected),
    ).fetchone()
    if row is None:
        raise KeyError(f"Nie znaleziono grupy „{old_selected}”.")
    collision = connection.execute(
        "SELECT id FROM user_watchlist_groups WHERE user_id=? AND name=? COLLATE NOCASE AND id<>?",
        (int(user_id), new_selected, int(row[0])),
    ).fetchone()
    if collision is not None:
        raise ValueError(f"Grupa „{new_selected}” już istnieje.")
    connection.execute(
        "UPDATE user_watchlist_groups SET name=? WHERE id=? AND user_id=?",
        (new_selected, int(row[0]), int(user_id)),
    )
    connection.execute(
        """
        UPDATE user_watchlist_settings
        SET group_name=?
        WHERE user_id=? AND group_name=? COLLATE NOCASE
        """,
        (new_selected, int(user_id), old_selected),
    )
    connection.commit()
    return next(item for item in list_groups(connection, user_id) if item["name"].casefold() == new_selected.casefold())


def delete_group(connection: sqlite3.Connection, user_id: int, name: object) -> None:
    selected = _normalize_name(name)
    _bootstrap_existing(connection, user_id)
    members = connection.execute(
        """
        SELECT COUNT(*) FROM user_watchlist_settings
        WHERE user_id=? AND group_name=? COLLATE NOCASE
        """,
        (int(user_id), selected),
    ).fetchone()[0]
    if int(members or 0) > 0:
        raise ValueError(
            f"Grupa „{selected}” zawiera {int(members)} instrumentów. "
            "Najpierw przenieś je do innej grupy lub usuń przypisanie."
        )
    cur = connection.execute(
        "DELETE FROM user_watchlist_groups WHERE user_id=? AND name=? COLLATE NOCASE",
        (int(user_id), selected),
    )
    if cur.rowcount == 0:
        raise KeyError(f"Nie znaleziono grupy „{selected}”.")
    connection.commit()


def assign_item_group(
    connection: sqlite3.Connection,
    user_id: int,
    market: object,
    ticker: object,
    group_name: object,
) -> str:
    selected_market = str(market or "").strip().upper()
    selected_ticker = str(ticker or "").strip().upper()
    if not selected_market or not selected_ticker:
        raise ValueError("Rynek i ticker są wymagane.")
    selected_group = " ".join(str(group_name or "").strip().split())
    if selected_group:
        selected_group = _normalize_name(selected_group)
        _bootstrap_existing(connection, user_id)
        exists = connection.execute(
            "SELECT 1 FROM user_watchlist_groups WHERE user_id=? AND name=? COLLATE NOCASE",
            (int(user_id), selected_group),
        ).fetchone()
        if exists is None:
            raise ValueError(f"Grupa „{selected_group}” nie istnieje.")
    row = connection.execute(
        """
        SELECT s.watchlist_id
        FROM user_watchlist_settings s
        JOIN watchlist w ON w.id=s.watchlist_id
        WHERE s.user_id=? AND UPPER(w.market)=? AND UPPER(w.ticker)=?
        LIMIT 1
        """,
        (int(user_id), selected_market, selected_ticker),
    ).fetchone()
    if row is None:
        raise KeyError(f"Nie znaleziono pozycji {selected_market}:{selected_ticker} w Watchliście użytkownika.")
    connection.execute(
        "UPDATE user_watchlist_settings SET group_name=? WHERE user_id=? AND watchlist_id=?",
        (selected_group, int(user_id), int(row[0])),
    )
    connection.commit()
    return selected_group
