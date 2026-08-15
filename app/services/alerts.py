from __future__ import annotations

from datetime import date, datetime, timedelta
import sqlite3
from typing import Any

from app.portfolio.positions import valued_positions
from app.services.watchlist import signal as watchlist_signal


DEFAULT_SETTINGS = {
    "combined_score_min": 78.0,
    "near_buy_pct": 3.0,
    "event_days": 7.0,
    "max_position_pct": 12.0,
    "volume_ratio_min": 1.5,
    "ema200_alert": 1.0,
    "scope_portfolio": 1.0,
    "scope_watchlist": 1.0,
    "scope_scanner": 1.0,
}


def _legacy_admin_user_id(connection: sqlite3.Connection) -> int | None:
    try:
        row = connection.execute(
            "SELECT id FROM auth_users WHERE role='ADMIN' ORDER BY enabled DESC,id ASC LIMIT 1"
        ).fetchone()
    except sqlite3.Error:
        return None
    if row is None:
        return None
    return int(row["id"] if isinstance(row, sqlite3.Row) else row[0])


def _effective_user_id(connection: sqlite3.Connection, user_id: int | None) -> int | None:
    return int(user_id) if user_id is not None else _legacy_admin_user_id(connection)


def _stored_alert_key(alert_key: str, user_id: int | None) -> str:
    return alert_key if user_id is None else f"USER:{int(user_id)}:{alert_key}"


def ensure_alert_settings(connection: sqlite3.Connection, user_id: int | None = None) -> None:
    if user_id is None:
        for key, value in DEFAULT_SETTINGS.items():
            connection.execute("INSERT OR IGNORE INTO alert_settings(key,value) VALUES(?,?)", (key,value))
    else:
        for key, value in DEFAULT_SETTINGS.items():
            connection.execute("INSERT OR IGNORE INTO user_alert_settings(user_id,key,value) VALUES(?,?,?)", (int(user_id),key,value))
    connection.commit()


def get_settings(connection: sqlite3.Connection, user_id: int | None = None) -> dict[str, float]:
    ensure_alert_settings(connection, user_id=user_id)
    rows = connection.execute("SELECT key,value FROM alert_settings").fetchall() if user_id is None else connection.execute("SELECT key,value FROM user_alert_settings WHERE user_id=?", (int(user_id),)).fetchall()
    return {row["key"]: float(row["value"]) for row in rows}


def update_setting(connection: sqlite3.Connection, key: str, value: float, user_id: int | None = None) -> None:
    if user_id is None:
        connection.execute("INSERT INTO alert_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key,value))
    else:
        connection.execute("INSERT INTO user_alert_settings(user_id,key,value) VALUES(?,?,?) ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value", (int(user_id),key,value))
    connection.commit()


def _upsert_alert(
    connection: sqlite3.Connection,
    *,
    alert_key: str,
    ticker: str,
    company_name: str,
    category: str,
    priority: int,
    title: str,
    reason: str,
    current_value: float | None = None,
    threshold_value: float | None = None,
    event_date: str = "",
    source: str = "",
    user_id: int | None = None,
) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    owner_user_id = _effective_user_id(connection, user_id)
    alert_key = _stored_alert_key(alert_key, user_id)
    existing = connection.execute(
        "SELECT id,status,first_seen FROM alerts WHERE alert_key=?",
        (alert_key,),
    ).fetchone()

    if existing is None:
        cursor = connection.execute(
            """
            INSERT INTO alerts(
                alert_key,ticker,company_name,category,priority,title,reason,
                current_value,threshold_value,event_date,status,first_seen,
                last_seen,acknowledged_at,closed_at,source
            ) VALUES(?,?,?,?,?,?,?,?,?,?,'NOWY',?,?, '', '', ?)
            """,
            (
                alert_key,
                ticker,
                company_name,
                category,
                priority,
                title,
                reason,
                current_value,
                threshold_value,
                event_date,
                now,
                now,
                source,
            ),
        )
        if owner_user_id is not None:
            connection.execute("INSERT OR REPLACE INTO alert_owners(alert_id,user_id) VALUES(?,?)", (int(cursor.lastrowid), int(owner_user_id)))
        connection.execute(
            """
            INSERT INTO alert_history(
                alert_key,event_time,event_type,details
            ) VALUES(?,?,?,?)
            """,
            (alert_key, now, "UTWORZONY", reason),
        )
        return

    if owner_user_id is not None:
        connection.execute("INSERT OR REPLACE INTO alert_owners(alert_id,user_id) VALUES(?,?)", (int(existing["id"]), int(owner_user_id)))

    status = existing["status"]
    if status == "ZAMKNIĘTY":
        status = "NOWY"
        connection.execute(
            """
            INSERT INTO alert_history(
                alert_key,event_time,event_type,details
            ) VALUES(?,?,?,?)
            """,
            (alert_key, now, "PONOWNIE OTWARTY", reason),
        )

    connection.execute(
        """
        UPDATE alerts SET
            ticker=?,
            company_name=?,
            category=?,
            priority=?,
            title=?,
            reason=?,
            current_value=?,
            threshold_value=?,
            event_date=?,
            status=?,
            last_seen=?,
            closed_at='',
            source=?
        WHERE alert_key=?
        """,
        (
            ticker,
            company_name,
            category,
            priority,
            title,
            reason,
            current_value,
            threshold_value,
            event_date,
            status,
            now,
            source,
            alert_key,
        ),
    )


def _portfolio_lookup(
    connection: sqlite3.Connection,
    user_id: int | None = None,
) -> tuple[dict[str, float], dict[str, str], float]:
    positions = valued_positions(connection, user_id=user_id)
    values: dict[str, float] = {}
    names: dict[str, str] = {}
    total = 0.0
    for position in positions:
        value = float(position["value_pln"])
        values[position["ticker"]] = values.get(position["ticker"], 0.0) + value
        names[position["ticker"]] = position["name"]
        total += value
    return values, names, total


def generate_alerts(connection: sqlite3.Connection, user_id: int | None = None) -> dict[str, Any]:
    settings = get_settings(connection, user_id=user_id)
    active_keys: set[str] = set()
    created_categories: dict[str, int] = {}

    quotes = {
        row["ticker"]: float(row["price"])
        for row in connection.execute(
            "SELECT ticker,price FROM quotes"
        ).fetchall()
    }
    portfolio_values, portfolio_names, portfolio_total = _portfolio_lookup(
        connection, user_id=user_id
    )

    def register(category: str) -> None:
        created_categories[category] = created_categories.get(category, 0) + 1

    # Watchlista: poziomy zakupu, stop i redukcja.
    if settings.get("scope_watchlist", 1):
        watch_rows = connection.execute(
            "SELECT * FROM watchlist WHERE enabled=1"
        ).fetchall()
        for row in watch_rows:
            ticker = row["ticker"]
            price = quotes.get(ticker, 0.0)
            sig = watchlist_signal(price, row)

            if sig in {"KUP 1", "KUP 2", "KUP 3"}:
                priority = {"KUP 3": 1, "KUP 2": 2, "KUP 1": 3}[sig]
                key = f"WATCH_BUY:{ticker}:{sig}"
                active_keys.add(key)
                _upsert_alert(
                    connection,
                    user_id=user_id,
                    alert_key=key,
                    ticker=ticker,
                    company_name=row["name"],
                    category="ZAKUP",
                    priority=priority,
                    title=sig,
                    reason=(
                        f"Kurs {price:.4f} wszedł w strefę {sig}. "
                        f"Poziomy: {row['buy1']}, {row['buy2']}, {row['buy3']}."
                    ),
                    current_value=price,
                    threshold_value=(
                        row["buy3"]
                        if sig == "KUP 3"
                        else row["buy2"]
                        if sig == "KUP 2"
                        else row["buy1"]
                    ),
                    source="Watchlista",
                )
                register("ZAKUP")

            elif sig == "BLISKO ZAKUPU":
                key = f"WATCH_NEAR:{ticker}"
                active_keys.add(key)
                _upsert_alert(
                    connection,
                    user_id=user_id,
                    alert_key=key,
                    ticker=ticker,
                    company_name=row["name"],
                    category="ZAKUP",
                    priority=4,
                    title="BLISKO ZAKUPU",
                    reason=(
                        f"Kurs {price:.4f} znajduje się nie więcej niż "
                        f"{settings['near_buy_pct']:.1f}% powyżej poziomu Kup 1."
                    ),
                    current_value=price,
                    threshold_value=row["buy1"],
                    source="Watchlista",
                )
                register("ZAKUP")

            elif sig == "STOP / WERYFIKUJ":
                key = f"WATCH_STOP:{ticker}"
                active_keys.add(key)
                _upsert_alert(
                    connection,
                    user_id=user_id,
                    alert_key=key,
                    ticker=ticker,
                    company_name=row["name"],
                    category="RYZYKO",
                    priority=1,
                    title="STOP / WERYFIKUJ",
                    reason=(
                        f"Kurs {price:.4f} osiągnął lub spadł poniżej "
                        f"poziomu stop {row['stop_loss']}."
                    ),
                    current_value=price,
                    threshold_value=row["stop_loss"],
                    source="Watchlista",
                )
                register("RYZYKO")

            elif sig == "REDUKUJ":
                key = f"WATCH_REDUCE:{ticker}"
                active_keys.add(key)
                _upsert_alert(
                    connection,
                    user_id=user_id,
                    alert_key=key,
                    ticker=ticker,
                    company_name=row["name"],
                    category="SPRZEDAŻ",
                    priority=3,
                    title="REDUKUJ / TAKE PROFIT",
                    reason=(
                        f"Kurs {price:.4f} osiągnął poziom realizacji "
                        f"{row['take_profit']}."
                    ),
                    current_value=price,
                    threshold_value=row["take_profit"],
                    source="Watchlista",
                )
                register("SPRZEDAŻ")

    # Portfel: przekroczona waga.
    if settings.get("scope_portfolio", 1) and portfolio_total > 0:
        limit = settings["max_position_pct"]
        for ticker, value in portfolio_values.items():
            weight = value / portfolio_total * 100
            if weight <= limit:
                continue
            key = f"POSITION_WEIGHT:{ticker}"
            active_keys.add(key)
            _upsert_alert(
                connection,
                user_id=user_id,
                alert_key=key,
                ticker=ticker,
                company_name=portfolio_names.get(ticker, ticker),
                category="RYZYKO",
                priority=2,
                title="PRZEKROCZONA WAGA",
                reason=(
                    f"Pozycja stanowi {weight:.2f}% portfela przy limicie "
                    f"{limit:.2f}%."
                ),
                current_value=weight,
                threshold_value=limit,
                source="Portfel",
            )
            register("RYZYKO")

    # Ranking łączny, wolumen i EMA200.
    if settings.get("scope_scanner", 1):
        score_rows = connection.execute(
            """
            SELECT
                c.ticker,c.name,c.combined_score,c.combined_rating,
                s.price,s.ema200,s.volume_ratio,s.trend,s.scan_time
            FROM combined_scores c
            LEFT JOIN scanner_results s
              ON UPPER(s.ticker)=UPPER(c.ticker)
             AND UPPER(s.market)=UPPER(c.market)
            """
        ).fetchall()
        minimum = settings["combined_score_min"]
        volume_min = settings["volume_ratio_min"]

        for row in score_rows:
            ticker = row["ticker"]
            combined = float(row["combined_score"] or 0)
            if combined >= minimum:
                key = f"COMBINED_SCORE:{ticker}"
                active_keys.add(key)
                _upsert_alert(
                    connection,
                    user_id=user_id,
                    alert_key=key,
                    ticker=ticker,
                    company_name=row["name"],
                    category="RANKING",
                    priority=3 if combined < 85 else 2,
                    title="WYSOKA OCENA ŁĄCZNA",
                    reason=(
                        f"Ranking techniczno-fundamentalny wynosi "
                        f"{combined:.0f}/100 ({row['combined_rating']})."
                    ),
                    current_value=combined,
                    threshold_value=minimum,
                    source="Ranking łączny",
                )
                register("RANKING")

            if (
                row["volume_ratio"] is not None
                and float(row["volume_ratio"]) >= volume_min
            ):
                ratio = float(row["volume_ratio"])
                key = f"VOLUME:{ticker}"
                active_keys.add(key)
                _upsert_alert(
                    connection,
                    user_id=user_id,
                    alert_key=key,
                    ticker=ticker,
                    company_name=row["name"],
                    category="TECHNIKA",
                    priority=4,
                    title="PODWYŻSZONY WOLUMEN",
                    reason=(
                        f"Wolumen wynosi {ratio:.2f} średniej 20-sesyjnej "
                        f"(próg {volume_min:.2f})."
                    ),
                    current_value=ratio,
                    threshold_value=volume_min,
                    source="Skaner",
                )
                register("TECHNIKA")

            if (
                settings.get("ema200_alert", 1)
                and row["price"] is not None
                and row["ema200"] is not None
                and float(row["price"]) < float(row["ema200"])
            ):
                price = float(row["price"])
                ema200 = float(row["ema200"])
                key = f"BELOW_EMA200:{ticker}"
                active_keys.add(key)
                _upsert_alert(
                    connection,
                    user_id=user_id,
                    alert_key=key,
                    ticker=ticker,
                    company_name=row["name"],
                    category="TECHNIKA",
                    priority=4,
                    title="KURS PONIŻEJ EMA200",
                    reason=(
                        f"Kurs {price:.4f} znajduje się poniżej EMA200 "
                        f"{ema200:.4f}."
                    ),
                    current_value=price,
                    threshold_value=ema200,
                    source="Skaner",
                )
                register("TECHNIKA")

    # Kalendarz.
    days_limit = int(settings["event_days"])
    today = date.today()
    end_date = today + timedelta(days=days_limit)
    event_rows = connection.execute(
        """
        SELECT *
        FROM calendar_events
        WHERE status NOT IN ('ZREALIZOWANE','ANULOWANE')
          AND event_date BETWEEN ? AND ?
        ORDER BY event_date
        """,
        (today.isoformat(), end_date.isoformat()),
    ).fetchall()

    for row in event_rows:
        event_day = datetime.strptime(row["event_date"], "%Y-%m-%d").date()
        days = (event_day - today).days
        key = f"CALENDAR:{row['id']}"
        active_keys.add(key)
        priority = 1 if days <= 1 else 2 if days <= 3 else 3
        _upsert_alert(
            connection,
            user_id=user_id,
            alert_key=key,
            ticker=row["ticker"],
            company_name=row["company_name"],
            category="KALENDARZ",
            priority=priority,
            title=row["event_type"],
            reason=(
                "Wydarzenie jest dzisiaj."
                if days == 0
                else f"Wydarzenie za {days} dni."
            ),
            current_value=float(days),
            threshold_value=float(days_limit),
            event_date=row["event_date"],
            source="Kalendarz",
        )
        register("KALENDARZ")

    # Brak kursu dla otwartej pozycji.
    for ticker, value in portfolio_values.items():
        if value > 0 and ticker not in quotes:
            key = f"MISSING_QUOTE:{ticker}"
            active_keys.add(key)
            _upsert_alert(
                connection,
                user_id=user_id,
                alert_key=key,
                ticker=ticker,
                company_name=portfolio_names.get(ticker, ticker),
                category="DANE",
                priority=2,
                title="BRAK AKTUALNEGO KURSU",
                reason="Otwarta pozycja nie ma zapisanego kursu w tabeli notowań.",
                source="Kontrola danych",
            )
            register("DANE")

    # Zamknięcie alertów, których warunek już nie występuje.
    now = datetime.now().isoformat(timespec="seconds")
    active_rows = connection.execute(
        """
        SELECT alert_key,status
        FROM alerts
        WHERE status != 'ZAMKNIĘTY'
        """
    ).fetchall()
    for row in active_rows:
        if row["alert_key"] in active_keys:
            continue
        connection.execute(
            """
            UPDATE alerts
            SET status='ZAMKNIĘTY',closed_at=?,last_seen=?
            WHERE alert_key=?
            """,
            (now, now, row["alert_key"]),
        )
        connection.execute(
            """
            INSERT INTO alert_history(
                alert_key,event_time,event_type,details
            ) VALUES(?,?,?,?)
            """,
            (
                row["alert_key"],
                now,
                "AUTOMATYCZNIE ZAMKNIĘTY",
                "Warunek alertu nie jest już spełniony.",
            ),
        )

    connection.commit()
    return {
        "active_count": len(active_keys),
        "categories": created_categories,
    }


def list_alerts(
    connection: sqlite3.Connection,
    status: str = "AKTYWNE",
    category: str = "WSZYSTKIE",
    priority_max: int = 5,
    search: str = "",
    user_id: int | None = None,
) -> list[sqlite3.Row]:
    if user_id is None:
        sql = "SELECT * FROM alerts WHERE priority <= ?"
        params: list[Any] = [priority_max]
    else:
        sql = "SELECT a.* FROM alerts a JOIN alert_owners o ON o.alert_id=a.id WHERE o.user_id=? AND a.priority <= ?"
        params = [int(user_id), priority_max]

    if status == "AKTYWNE":
        sql += " AND status IN ('NOWY','POTWIERDZONY')"
    elif status != "WSZYSTKIE":
        sql += " AND status=?"
        params.append(status)

    if category != "WSZYSTKIE":
        sql += " AND category=?"
        params.append(category)

    if search:
        term = f"%{search}%"
        sql += " AND (ticker LIKE ? OR company_name LIKE ? OR title LIKE ?)"
        params.extend([term, term, term])

    sql += """
        ORDER BY
            CASE status WHEN 'NOWY' THEN 0 WHEN 'POTWIERDZONY' THEN 1 ELSE 2 END,
            priority,
            last_seen DESC
    """
    return connection.execute(sql, params).fetchall()


def acknowledge_alert(
    connection: sqlite3.Connection,
    alert_id: int,
    user_id: int | None = None,
) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    if user_id is None:
        row = connection.execute("SELECT alert_key FROM alerts WHERE id=?", (alert_id,)).fetchone()
    else:
        row = connection.execute("SELECT a.alert_key FROM alerts a JOIN alert_owners o ON o.alert_id=a.id WHERE a.id=? AND o.user_id=?", (alert_id,int(user_id))).fetchone()
    if row is None:
        return
    connection.execute(
        """
        UPDATE alerts
        SET status='POTWIERDZONY',acknowledged_at=?
        WHERE id=?
        """,
        (now, alert_id),
    )
    connection.execute(
        """
        INSERT INTO alert_history(
            alert_key,event_time,event_type,details
        ) VALUES(?,?,?,?)
        """,
        (row["alert_key"], now, "POTWIERDZONY", "Alert potwierdzony przez użytkownika."),
    )
    connection.commit()


def close_alert(
    connection: sqlite3.Connection,
    alert_id: int,
    user_id: int | None = None,
) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    if user_id is None:
        row = connection.execute("SELECT alert_key FROM alerts WHERE id=?", (alert_id,)).fetchone()
    else:
        row = connection.execute("SELECT a.alert_key FROM alerts a JOIN alert_owners o ON o.alert_id=a.id WHERE a.id=? AND o.user_id=?", (alert_id,int(user_id))).fetchone()
    if row is None:
        return
    connection.execute(
        """
        UPDATE alerts
        SET status='ZAMKNIĘTY',closed_at=?
        WHERE id=?
        """,
        (now, alert_id),
    )
    connection.execute(
        """
        INSERT INTO alert_history(
            alert_key,event_time,event_type,details
        ) VALUES(?,?,?,?)
        """,
        (row["alert_key"], now, "ZAMKNIĘTY RĘCZNIE", "Alert zamknięty przez użytkownika."),
    )
    connection.commit()


def alert_history(
    connection: sqlite3.Connection,
    alert_key: str,
) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT *
        FROM alert_history
        WHERE alert_key=?
        ORDER BY event_time DESC
        """,
        (alert_key,),
    ).fetchall()
