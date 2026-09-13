from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import sqlite3
from typing import Any

BUY_SIGNALS = {"KUP 1", "KUP 2", "KUP 3"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _signal(price: float, row: sqlite3.Row) -> str | None:
    """Return the canonical HA9 buy-signal state.

    HA9 history intentionally tracks only the same purchase-state vocabulary used
    by the HA9a Buy Signals API.  Risk/proximity states belong to other engines and
    must not become Home Assistant purchase-transition events.  Missing/invalid
    prices are ignored so a temporary quote outage cannot create a fake transition.
    """
    if price <= 0:
        return None
    buy3 = row["buy3"]
    buy2 = row["buy2"]
    buy1 = row["buy1"]
    if buy3 is not None and price <= float(buy3):
        return "KUP 3"
    if buy2 is not None and price <= float(buy2):
        return "KUP 2"
    if buy1 is not None and price <= float(buy1):
        return "KUP 1"
    return "CZEKAJ"


def _event_key(*, user_id: int, market: str, ticker: str, before: str, after: str, quote_time: str) -> str:
    raw = "|".join((str(user_id), market, ticker, before, after, quote_time))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def reconcile_buy_signal_history(connection: sqlite3.Connection, *, user_id: int | None = None) -> dict[str, Any]:
    """Persist per-user signal state and durable transitions.

    First observation is a baseline only.  Subsequent distinct signal changes create
    one durable event.  State is persisted in SQLite, therefore process/HA restarts
    do not replay an already observed transition.
    """
    required_tables = (
        "user_watchlist_settings",
        "watchlist",
        "quotes",
        "buy_signal_state",
        "buy_signal_events",
    )
    for table in required_tables:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
            (table,),
        ).fetchone()
        if exists is None:
            return {"observed": 0, "baselines": 0, "events_created": 0, "unchanged": 0}

    params: list[Any] = []
    user_filter = ""
    if user_id is not None:
        user_filter = " AND s.user_id=?"
        params.append(int(user_id))

    rows = connection.execute(
        """
        SELECT s.user_id, w.id AS watchlist_id, UPPER(TRIM(w.market)) AS market,
               UPPER(TRIM(w.ticker)) AS ticker, COALESCE(w.name,w.ticker) AS name,
               COALESCE(w.currency,'') AS currency,
               s.buy1, s.buy2, s.buy3,
               COALESCE(q.price,0.0) AS current_price,
               COALESCE(q.quote_time,'') AS quote_time
        FROM user_watchlist_settings s
        JOIN watchlist w ON w.id=s.watchlist_id
        LEFT JOIN quotes q ON q.ticker=w.ticker
        WHERE s.enabled=1
        """ + user_filter + " ORDER BY s.user_id, market, ticker",
        params,
    ).fetchall()

    observed_count = 0
    baseline_count = 0
    event_count = 0
    unchanged_count = 0
    observed_at = _now()

    for row in rows:
        uid = int(row["user_id"])
        market = str(row["market"] or "").strip().upper()
        ticker = str(row["ticker"] or "").strip().upper()
        if not market or not ticker:
            continue
        price = float(row["current_price"] or 0.0)
        quote_time = str(row["quote_time"] or "")
        current = _signal(price, row)
        if current is None:
            continue
        observed_count += 1

        previous_row = connection.execute(
            "SELECT signal FROM buy_signal_state WHERE user_id=? AND market=? AND ticker=?",
            (uid, market, ticker),
        ).fetchone()

        if previous_row is None:
            connection.execute(
                """
                INSERT INTO buy_signal_state(
                    user_id,market,ticker,signal,current_price,quote_time,observed_at
                ) VALUES(?,?,?,?,?,?,?)
                """,
                (uid, market, ticker, current, price, quote_time, observed_at),
            )
            baseline_count += 1
            continue

        previous = str(previous_row["signal"] or "")
        if previous == current:
            connection.execute(
                """
                UPDATE buy_signal_state
                SET current_price=?,quote_time=?,observed_at=?
                WHERE user_id=? AND market=? AND ticker=?
                """,
                (price, quote_time, observed_at, uid, market, ticker),
            )
            unchanged_count += 1
            continue

        key = _event_key(
            user_id=uid, market=market, ticker=ticker,
            before=previous, after=current, quote_time=quote_time,
        )
        cursor = connection.execute(
            """
            INSERT OR IGNORE INTO buy_signal_events(
                event_key,user_id,market,ticker,name,currency,
                from_signal,to_signal,current_price,quote_time,created_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                key, uid, market, ticker, str(row["name"] or ticker),
                str(row["currency"] or ""), previous, current,
                price, quote_time, observed_at,
            ),
        )
        if int(cursor.rowcount or 0) > 0:
            event_count += 1
        connection.execute(
            """
            UPDATE buy_signal_state
            SET signal=?,current_price=?,quote_time=?,observed_at=?
            WHERE user_id=? AND market=? AND ticker=?
            """,
            (current, price, quote_time, observed_at, uid, market, ticker),
        )

    connection.commit()
    return {
        "observed": observed_count,
        "baselines": baseline_count,
        "events_created": event_count,
        "unchanged": unchanged_count,
    }


def list_buy_signal_events(connection: sqlite3.Connection, *, user_id: int, limit: int = 100) -> list[dict[str, Any]]:
    selected_limit = max(1, min(int(limit), 500))
    rows = connection.execute(
        """
        SELECT id,event_key,user_id,market,ticker,name,currency,
               from_signal,to_signal,current_price,quote_time,created_at
        FROM buy_signal_events
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT ?
        """,
        (int(user_id), selected_limit),
    ).fetchall()
    return [dict(row) for row in rows]



def list_buy_signal_events_after_id(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    after_id: int = 0,
    limit: int = 100,
) -> list[dict[str, Any]]:
    selected_after_id = max(0, int(after_id))
    selected_limit = max(1, min(int(limit), 500))
    rows = connection.execute(
        """
        SELECT id,event_key,user_id,market,ticker,name,currency,
               from_signal,to_signal,current_price,quote_time,created_at
        FROM buy_signal_events
        WHERE user_id=? AND id>?
        ORDER BY id ASC
        LIMIT ?
        """,
        (int(user_id), selected_after_id, selected_limit),
    ).fetchall()
    return [dict(row) for row in rows]


__all__ = ["BUY_SIGNALS", "reconcile_buy_signal_history", "list_buy_signal_events", "list_buy_signal_events_after_id"]
