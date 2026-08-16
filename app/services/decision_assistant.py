from __future__ import annotations

from datetime import date, datetime, timedelta
import json
import math
import sqlite3
from typing import Any

from app.portfolio.positions import valued_positions
from app.services.watchlist import signal as watchlist_signal


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def available_tickers(connection: sqlite3.Connection) -> list[dict[str, str]]:
    items: dict[str, dict[str, str]] = {}

    for row in connection.execute(
        "SELECT ticker,name,market,currency FROM instruments"
    ).fetchall():
        items[row["ticker"]] = {
            "ticker": row["ticker"],
            "name": row["name"],
            "market": row["market"],
            "currency": row["currency"],
        }

    for table in ("watchlist", "scanner_results", "fundamentals"):
        try:
            rows = connection.execute(
                f"SELECT ticker,name,market,currency FROM {table}"
            ).fetchall()
        except sqlite3.OperationalError:
            continue
        for row in rows:
            items.setdefault(
                row["ticker"],
                {
                    "ticker": row["ticker"],
                    "name": row["name"],
                    "market": row["market"],
                    "currency": row["currency"],
                },
            )

    return sorted(items.values(), key=lambda item: (item["name"], item["ticker"]))


def _position_summary(
    connection: sqlite3.Connection,
    ticker: str,
    user_id: int | None = None,
) -> dict[str, float]:
    positions = valued_positions(connection, user_id=user_id)
    selected = [row for row in positions if row["ticker"] == ticker]
    all_value = sum(_safe_float(row["value_pln"]) for row in positions)

    shares = sum(_safe_float(row["shares"]) for row in selected)
    value_pln = sum(_safe_float(row["value_pln"]) for row in selected)
    gain_pln = sum(_safe_float(row["unrealized_pln"]) for row in selected)

    if shares > 0:
        average_price = (
            sum(
                _safe_float(row["avg_price"]) * _safe_float(row["shares"])
                for row in selected
            )
            / shares
        )
    else:
        average_price = 0.0

    return {
        "shares": shares,
        "value_pln": value_pln,
        "gain_pln": gain_pln,
        "avg_price": average_price,
        "portfolio_total": all_value,
        "weight_pct": value_pln / all_value * 100 if all_value > 0 else 0.0,
    }


def _fx_rate(connection: sqlite3.Connection, currency: str) -> float:
    if currency == "PLN":
        return 1.0
    pair = f"{currency}PLN"
    row = connection.execute(
        "SELECT rate FROM fx_rates WHERE pair=?",
        (pair,),
    ).fetchone()
    return _safe_float(row["rate"]) if row else 0.0


def _upcoming_events(
    connection: sqlite3.Connection,
    ticker: str,
    days: int = 14,
    user_id: int | None = None,
) -> list[sqlite3.Row]:
    start = date.today()
    end = start + timedelta(days=days)
    if user_id is None:
        return connection.execute(
            """
            SELECT event_type,event_date,status,notes
            FROM calendar_events
            WHERE ticker=?
              AND event_date BETWEEN ? AND ?
              AND status NOT IN ('ZREALIZOWANE','ANULOWANE')
            ORDER BY event_date
            """,
            (ticker, start.isoformat(), end.isoformat()),
        ).fetchall()

    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='calendar_event_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return []

    return connection.execute(
        """
        SELECT e.event_type,e.event_date,e.status,e.notes
        FROM calendar_events e
        JOIN calendar_event_owners o
          ON o.calendar_event_id=e.id
         AND o.user_id=?
        WHERE e.ticker=?
          AND e.event_date BETWEEN ? AND ?
          AND e.status NOT IN ('ZREALIZOWANE','ANULOWANE')
        ORDER BY e.event_date
        """,
        (int(user_id), ticker, start.isoformat(), end.isoformat()),
    ).fetchall()


def _active_alerts(
    connection: sqlite3.Connection,
    ticker: str,
    user_id: int | None = None,
) -> list[sqlite3.Row]:
    if user_id is None:
        return connection.execute(
            """
            SELECT priority,category,title,reason,status
            FROM alerts
            WHERE ticker=?
              AND status IN ('NOWY','POTWIERDZONY')
            ORDER BY priority,last_seen DESC
            """,
            (ticker,),
        ).fetchall()

    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='alert_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return []

    return connection.execute(
        """
        SELECT a.priority,a.category,a.title,a.reason,a.status
        FROM alerts a
        JOIN alert_owners o
          ON o.alert_id=a.id
         AND o.user_id=?
        WHERE a.ticker=?
          AND a.status IN ('NOWY','POTWIERDZONY')
        ORDER BY a.priority,a.last_seen DESC
        """,
        (int(user_id), ticker),
    ).fetchall()


def _watchlist_row(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    user_id: int | None = None,
):
    base = connection.execute(
        """
        SELECT *
        FROM watchlist
        WHERE UPPER(market)=?
          AND UPPER(ticker)=UPPER(?)
        LIMIT 1
        """,
        (str(market or "").strip().upper(), ticker),
    ).fetchone()
    if base is None or user_id is None:
        return base

    settings_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='user_watchlist_settings' LIMIT 1"
    ).fetchone()
    if settings_table is None:
        return None

    private = connection.execute(
        """
        SELECT *
        FROM user_watchlist_settings
        WHERE user_id=?
          AND watchlist_id=?
        LIMIT 1
        """,
        (int(user_id), int(base["id"])),
    ).fetchone()
    if private is None:
        return None

    merged = dict(base)
    for key in (
        "enabled", "group_name", "buy1", "buy2", "buy3",
        "fair_value", "fair_value_source", "stop_loss",
        "take_profit", "target_weight", "notes",
    ):
        if key in private.keys():
            merged[key] = private[key]
    return merged


def analyze_decision(
    connection: sqlite3.Connection,
    ticker: str,
    planned_shares: int,
    available_cash: float,
    max_position_pct: float,
    event_buffer_days: int = 7,
    market: str | None = None,
    user_id: int | None = None,
) -> dict[str, Any]:
    normalized_market = str(market or "").strip().upper()
    instrument = connection.execute(
        """
        SELECT ticker,name,market,currency
        FROM instruments
        WHERE ticker=?
          AND (? = '' OR UPPER(market) = ?)
        """,
        (ticker, normalized_market, normalized_market),
    ).fetchone()

    if instrument is None:
        instrument = connection.execute(
            """
            SELECT ticker,name,market,currency
            FROM watchlist
            WHERE ticker=?
              AND (? = '' OR UPPER(market) = ?)
            """,
            (ticker, normalized_market, normalized_market),
        ).fetchone()

    if instrument is None:
        instrument = connection.execute(
            """
            SELECT ticker,name,market,currency
            FROM scanner_results
            WHERE ticker=?
              AND (? = '' OR UPPER(market) = ?)
            """,
            (ticker, normalized_market, normalized_market),
        ).fetchone()

    if instrument is None:
        raise ValueError("Nie znaleziono wybranej spółki.")

    quote = connection.execute(
        "SELECT price,quote_time FROM quotes WHERE ticker=?",
        (ticker,),
    ).fetchone()
    instrument_market = str(instrument["market"] or "").strip().upper()

    scanner = connection.execute(
        """
        SELECT price,score,scan_signal,trend,rsi,ema20,ema50,ema200,
               support,resistance,volume_ratio,scan_time
        FROM scanner_results
        WHERE UPPER(market)=?
          AND UPPER(ticker)=UPPER(?)
        """,
        (instrument_market, ticker),
    ).fetchone()
    fundamentals = connection.execute(
        """
        SELECT fundamental_score,fundamental_rating,pe,ev_ebitda,roe,
               net_margin,revenue_growth,earnings_growth,debt_to_equity,
               dividend_yield,updated_at
        FROM fundamentals
        WHERE ticker=?
        """,
        (ticker,),
    ).fetchone()
    combined = connection.execute(
        """
        SELECT technical_score,fundamental_score,combined_score,
               combined_rating,updated_at
        FROM combined_scores
        WHERE ticker=?
        """,
        (ticker,),
    ).fetchone()
    watch = _watchlist_row(
        connection,
        market=instrument_market,
        ticker=ticker,
        user_id=user_id,
    )

    price = 0.0
    quote_time = ""
    if quote is not None:
        price = _safe_float(quote["price"])
        quote_time = quote["quote_time"]
    elif scanner is not None:
        price = _safe_float(scanner["price"])
        quote_time = scanner["scan_time"]

    currency = instrument["currency"]
    fx = _fx_rate(connection, currency)
    if currency != "PLN" and fx <= 0:
        raise ValueError(
            f"Brak kursu {currency}/PLN. Najpierw zaktualizuj dane."
        )
    if price <= 0:
        raise ValueError("Brak aktualnego kursu dla wybranej spółki.")

    position = _position_summary(connection, ticker, user_id=user_id)
    unit_pln = price * fx
    planned_shares = max(0, int(planned_shares))
    purchase_amount = planned_shares * unit_pln

    projected_total = position["portfolio_total"] + purchase_amount
    projected_value = position["value_pln"] + purchase_amount
    projected_weight = (
        projected_value / projected_total * 100 if projected_total > 0 else 0.0
    )
    cash_after = available_cash - purchase_amount

    technical_score = (
        _safe_float(combined["technical_score"])
        if combined is not None
        else _safe_float(scanner["score"]) if scanner is not None else 50.0
    )
    fundamental_score = (
        _safe_float(combined["fundamental_score"])
        if combined is not None
        else _safe_float(fundamentals["fundamental_score"])
        if fundamentals is not None
        else 50.0
    )
    combined_score = (
        _safe_float(combined["combined_score"])
        if combined is not None
        else technical_score * 0.4 + fundamental_score * 0.6
    )

    watch_signal = (
        watchlist_signal(price, watch) if watch is not None else "BRAK STRATEGII"
    )
    upcoming = _upcoming_events(connection, ticker, max(14, event_buffer_days), user_id=user_id)
    active_alerts = _active_alerts(connection, ticker, user_id=user_id)

    critical_alerts = [
        row for row in active_alerts
        if int(row["priority"]) <= 2
        and row["category"] in {"RYZYKO", "SPRZEDAŻ", "DANE"}
    ]
    events_in_buffer = []
    today = date.today()
    for event in upcoming:
        event_day = datetime.strptime(event["event_date"], "%Y-%m-%d").date()
        days = (event_day - today).days
        if days <= event_buffer_days:
            events_in_buffer.append((event, days))

    reasons_positive: list[str] = []
    reasons_negative: list[str] = []
    checks: list[dict[str, str]] = []

    if watch_signal in {"KUP 1", "KUP 2", "KUP 3"}:
        reasons_positive.append(f"Cena znajduje się w strefie {watch_signal}.")
        checks.append({"area": "Strategia", "status": "OK", "details": watch_signal})
    elif watch_signal == "BLISKO ZAKUPU":
        reasons_positive.append("Cena jest blisko pierwszej strefy zakupu.")
        checks.append(
            {"area": "Strategia", "status": "UWAGA", "details": watch_signal}
        )
    elif watch_signal in {"STOP / WERYFIKUJ", "REDUKUJ"}:
        reasons_negative.append(f"Watchlista generuje sygnał: {watch_signal}.")
        checks.append(
            {"area": "Strategia", "status": "BLOKADA", "details": watch_signal}
        )
    else:
        reasons_negative.append("Cena nie znajduje się w zdefiniowanej strefie zakupu.")
        checks.append(
            {"area": "Strategia", "status": "CZEKAJ", "details": watch_signal}
        )

    if combined_score >= 80:
        reasons_positive.append(
            f"Wysoka ocena łączna: {combined_score:.0f}/100."
        )
        checks.append(
            {
                "area": "Ranking",
                "status": "OK",
                "details": f"{combined_score:.0f}/100",
            }
        )
    elif combined_score >= 65:
        reasons_positive.append(
            f"Ocena łączna jest umiarkowanie dobra: {combined_score:.0f}/100."
        )
        checks.append(
            {
                "area": "Ranking",
                "status": "UWAGA",
                "details": f"{combined_score:.0f}/100",
            }
        )
    else:
        reasons_negative.append(
            f"Niska lub neutralna ocena łączna: {combined_score:.0f}/100."
        )
        checks.append(
            {
                "area": "Ranking",
                "status": "SŁABO",
                "details": f"{combined_score:.0f}/100",
            }
        )

    if scanner is not None and scanner["ema200"] is not None:
        ema200 = _safe_float(scanner["ema200"])
        if price >= ema200:
            reasons_positive.append("Kurs znajduje się powyżej EMA200.")
            checks.append(
                {
                    "area": "Trend",
                    "status": "OK",
                    "details": f"Kurs {price:.2f} ≥ EMA200 {ema200:.2f}",
                }
            )
        else:
            reasons_negative.append("Kurs znajduje się poniżej EMA200.")
            checks.append(
                {
                    "area": "Trend",
                    "status": "SŁABO",
                    "details": f"Kurs {price:.2f} < EMA200 {ema200:.2f}",
                }
            )

    if projected_weight <= max_position_pct:
        reasons_positive.append(
            f"Po zakupie udział wyniósłby {projected_weight:.2f}%, "
            f"poniżej limitu {max_position_pct:.2f}%."
        )
        checks.append(
            {
                "area": "Waga pozycji",
                "status": "OK",
                "details": f"{projected_weight:.2f}% / limit {max_position_pct:.2f}%",
            }
        )
    else:
        reasons_negative.append(
            f"Po zakupie udział wzrósłby do {projected_weight:.2f}%, "
            f"powyżej limitu {max_position_pct:.2f}%."
        )
        checks.append(
            {
                "area": "Waga pozycji",
                "status": "BLOKADA",
                "details": f"{projected_weight:.2f}% / limit {max_position_pct:.2f}%",
            }
        )

    if purchase_amount <= available_cash:
        checks.append(
            {
                "area": "Gotówka",
                "status": "OK",
                "details": f"Koszt {purchase_amount:.2f} zł",
            }
        )
    else:
        reasons_negative.append(
            f"Planowany zakup przekracza gotówkę o "
            f"{abs(cash_after):.2f} zł."
        )
        checks.append(
            {
                "area": "Gotówka",
                "status": "BLOKADA",
                "details": f"Brakuje {abs(cash_after):.2f} zł",
            }
        )

    if events_in_buffer:
        descriptions = [
            f"{event['event_type']} za {days} dni"
            for event, days in events_in_buffer
        ]
        reasons_negative.append(
            "Bliskie wydarzenie korporacyjne: " + ", ".join(descriptions) + "."
        )
        checks.append(
            {
                "area": "Kalendarz",
                "status": "UWAGA",
                "details": ", ".join(descriptions),
            }
        )
    else:
        checks.append(
            {
                "area": "Kalendarz",
                "status": "OK",
                "details": f"Brak wydarzeń w ciągu {event_buffer_days} dni",
            }
        )

    if critical_alerts:
        titles = ", ".join(row["title"] for row in critical_alerts)
        reasons_negative.append(f"Aktywne alerty wysokiego priorytetu: {titles}.")
        checks.append(
            {
                "area": "Alerty",
                "status": "BLOKADA",
                "details": titles,
            }
        )
    else:
        checks.append(
            {
                "area": "Alerty",
                "status": "OK",
                "details": "Brak krytycznych alertów",
            }
        )

    blocking = any(
        check["status"] == "BLOKADA"
        for check in checks
    )
    favorable_strategy = watch_signal in {"KUP 1", "KUP 2", "KUP 3"}
    near_strategy = watch_signal == "BLISKO ZAKUPU"

    if planned_shares <= 0:
        decision = "BRAK PLANOWANEGO ZAKUPU"
        confidence = 100
    elif blocking:
        decision = "NIE DOKUPUJ / WERYFIKUJ"
        confidence = 88
    elif events_in_buffer and favorable_strategy:
        decision = "KUP CZĘŚCIOWO LUB POCZEKAJ"
        confidence = 72
    elif favorable_strategy and combined_score >= 75:
        decision = "KUP ZGODNIE Z PLANEM"
        confidence = min(95, round(65 + (combined_score - 65) * 0.8))
    elif favorable_strategy:
        decision = "KUP MAŁĄ TRANSZĘ"
        confidence = 65
    elif near_strategy and combined_score >= 75:
        decision = "OBSERWUJ — BLISKO ZAKUPU"
        confidence = 70
    elif combined_score >= 82 and projected_weight <= max_position_pct:
        decision = "OBSERWUJ / CZEKAJ NA LEPSZĄ CENĘ"
        confidence = 74
    else:
        decision = "CZEKAJ"
        confidence = 70

    if planned_shares > 0 and position["shares"] > 0:
        projected_average_native = (
            position["avg_price"] * position["shares"] + price * planned_shares
        ) / (position["shares"] + planned_shares)
    elif planned_shares > 0:
        projected_average_native = price
    else:
        projected_average_native = position["avg_price"]

    narrative_parts = [
        f"{instrument['name']} ({ticker}) ma ocenę łączną "
        f"{combined_score:.0f}/100.",
        f"Aktualna pozycja to {position['shares']:.2f} akcji i "
        f"{position['weight_pct']:.2f}% portfela.",
    ]
    if planned_shares > 0:
        narrative_parts.append(
            f"Zakup {planned_shares} akcji kosztowałby około "
            f"{purchase_amount:.2f} zł i zwiększył udział do "
            f"{projected_weight:.2f}%."
        )
        narrative_parts.append(
            f"Szacowana nowa średnia cena wyniosłaby "
            f"{projected_average_native:.4f} {currency}."
        )
    narrative_parts.append(f"Wniosek mechaniczny: {decision}.")

    return {
        "ticker": ticker,
        "name": instrument["name"],
        "market": instrument["market"],
        "currency": currency,
        "price": price,
        "quote_time": quote_time,
        "fx": fx,
        "unit_pln": unit_pln,
        "planned_shares": planned_shares,
        "available_cash": available_cash,
        "purchase_amount_pln": purchase_amount,
        "cash_after_pln": cash_after,
        "current_shares": position["shares"],
        "current_avg_price": position["avg_price"],
        "current_value_pln": position["value_pln"],
        "current_gain_pln": position["gain_pln"],
        "current_weight_pct": position["weight_pct"],
        "projected_weight_pct": projected_weight,
        "projected_avg_price": projected_average_native,
        "max_position_pct": max_position_pct,
        "technical_score": technical_score,
        "fundamental_score": fundamental_score,
        "combined_score": combined_score,
        "combined_rating": (
            combined["combined_rating"] if combined is not None else ""
        ),
        "watch_signal": watch_signal,
        "trend": scanner["trend"] if scanner is not None else "",
        "rsi": _safe_float(scanner["rsi"]) if scanner is not None else 0.0,
        "support": _safe_float(scanner["support"]) if scanner is not None else 0.0,
        "resistance": (
            _safe_float(scanner["resistance"]) if scanner is not None else 0.0
        ),
        "pe": _safe_float(fundamentals["pe"]) if fundamentals is not None else 0.0,
        "ev_ebitda": (
            _safe_float(fundamentals["ev_ebitda"])
            if fundamentals is not None else 0.0
        ),
        "roe": _safe_float(fundamentals["roe"]) if fundamentals is not None else 0.0,
        "dividend_yield": (
            _safe_float(fundamentals["dividend_yield"])
            if fundamentals is not None else 0.0
        ),
        "upcoming_events": [
            {
                "type": event["event_type"],
                "date": event["event_date"],
                "days": days,
                "notes": event["notes"],
            }
            for event, days in events_in_buffer
        ],
        "active_alerts": [
            {
                "priority": row["priority"],
                "category": row["category"],
                "title": row["title"],
                "reason": row["reason"],
            }
            for row in active_alerts
        ],
        "checks": checks,
        "positive_reasons": reasons_positive,
        "negative_reasons": reasons_negative,
        "decision": decision,
        "confidence": confidence,
        "narrative": " ".join(narrative_parts),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }


def save_analysis(
    connection: sqlite3.Connection,
    analysis: dict[str, Any],
    user_id: int | None = None,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO decision_analyses(
            created_at,ticker,company_name,planned_shares,available_cash,
            purchase_amount_pln,current_weight_pct,projected_weight_pct,
            technical_score,fundamental_score,combined_score,watch_signal,
            decision,confidence,analysis_json
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            analysis["created_at"],
            analysis["ticker"],
            analysis["name"],
            analysis["planned_shares"],
            analysis["available_cash"],
            analysis["purchase_amount_pln"],
            analysis["current_weight_pct"],
            analysis["projected_weight_pct"],
            analysis["technical_score"],
            analysis["fundamental_score"],
            analysis["combined_score"],
            analysis["watch_signal"],
            analysis["decision"],
            analysis["confidence"],
            json.dumps(analysis, ensure_ascii=False),
        ),
    )
    analysis_id = int(cursor.lastrowid)
    if user_id is not None:
        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='decision_analysis_owners' LIMIT 1"
        ).fetchone()
        if owner_table is not None:
            connection.execute(
                "INSERT OR REPLACE INTO decision_analysis_owners("
                "decision_analysis_id,user_id) VALUES(?,?)",
                (analysis_id, int(user_id)),
            )
    connection.commit()
    return analysis_id


def analysis_history(
    connection: sqlite3.Connection,
    ticker: str = "",
    *,
    user_id: int | None = None,
    limit: int = 200,
) -> list[sqlite3.Row]:
    safe_limit = max(1, min(500, int(limit or 200)))

    if user_id is None:
        if ticker:
            return connection.execute(
                "SELECT * FROM decision_analyses "
                "WHERE ticker=? ORDER BY created_at DESC,id DESC LIMIT ?",
                (ticker, safe_limit),
            ).fetchall()
        return connection.execute(
            "SELECT * FROM decision_analyses "
            "ORDER BY created_at DESC,id DESC LIMIT ?",
            (safe_limit,),
        ).fetchall()

    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='decision_analysis_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return []

    sql = (
        "SELECT a.* FROM decision_analyses a "
        "JOIN decision_analysis_owners o "
        "ON o.decision_analysis_id=a.id AND o.user_id=?"
    )
    params: list[Any] = [int(user_id)]
    if ticker:
        sql += " WHERE a.ticker=?"
        params.append(ticker)
    sql += " ORDER BY a.created_at DESC,a.id DESC LIMIT ?"
    params.append(safe_limit)
    return connection.execute(sql, params).fetchall()


def analysis_by_id(
    connection: sqlite3.Connection,
    analysis_id: int,
    *,
    user_id: int | None = None,
):
    if user_id is None:
        return connection.execute(
            "SELECT * FROM decision_analyses WHERE id=?",
            (int(analysis_id),),
        ).fetchone()

    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='decision_analysis_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return None

    return connection.execute(
        """
        SELECT a.*
        FROM decision_analyses a
        JOIN decision_analysis_owners o
          ON o.decision_analysis_id=a.id
         AND o.user_id=?
        WHERE a.id=?
        """,
        (int(user_id), int(analysis_id)),
    ).fetchone()
