from __future__ import annotations

from datetime import date, datetime, timedelta
import re
import sqlite3
from typing import Any

import pandas as pd
import yfinance as yf

from app.services.calendar import save_event
from app.services.gpw_calendar_provider import SOURCE as GPW_CALENDAR_SOURCE, fetch_gpw_financial_calendar
from app.services.gpw_dividend_provider import SOURCE as GPW_DIVIDEND_SOURCE, fetch_gpw_dividend_calendar
from app.services.gpw_dividend_history import maintenance_years, sync_gpw_dividend_history
from app.market.provider_tickers import resolve_provider_ticker


EVENT_GROUPS = {
    "DZISIAJ": (0, 0),
    "7 DNI": (0, 7),
    "30 DNI": (0, 30),
    "PO TERMINIE": (-3650, -1),
}

YF_EVENT_MAP = {
    "Earnings Date": "RAPORT — WYNIKI",
    "Ex-Dividend Date": "DYWIDENDA — ODCIĘCIE",
    "Dividend Date": "DYWIDENDA — WYPŁATA",
}


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _date_string(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, pd.Timestamp):
        return value.date().isoformat()
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text or text.lower() in {"nan", "nat", "none"}:
        return ""
    try:
        return pd.Timestamp(value).date().isoformat()
    except Exception:
        return ""


def tracked_tickers(connection: sqlite3.Connection) -> list[dict[str, str]]:
    """Return portfolio and enabled-watchlist tickers, including watchlist-only rows."""
    rows = connection.execute(
        """
        SELECT DISTINCT i.ticker,i.ticker_full,i.name,i.market
        FROM instruments i
        WHERE i.ticker IN (
            SELECT ticker FROM trades
            UNION
            SELECT ticker FROM watchlist WHERE enabled=1
        )
        ORDER BY i.name,i.ticker
        """
    ).fetchall()

    output = []
    seen: set[str] = set()
    for row in rows:
        ticker = str(row["ticker"] or "").strip()
        if not ticker:
            continue
        seen.add(ticker.upper())
        output.append({
            "ticker": ticker,
            "name": row["name"] or ticker,
            "market": str(row["market"] or "").strip().upper(),
            "provider_ticker": resolve_provider_ticker(
                ticker=ticker,
                ticker_full=row["ticker_full"] or "",
                market=row["market"] or "",
            ),
        })

    columns = {str(row[1]) for row in connection.execute("PRAGMA table_info(watchlist)").fetchall()}
    if {"ticker", "enabled"}.issubset(columns):
        name_expr = "name" if "name" in columns else "'' AS name"
        market_expr = "market" if "market" in columns else "'' AS market"
        for row in connection.execute(
            f"SELECT ticker,{name_expr},{market_expr} FROM watchlist WHERE enabled=1 ORDER BY ticker"
        ).fetchall():
            ticker = str(row["ticker"] or "").strip()
            key = ticker.upper()
            if not ticker or key in seen:
                continue
            name = str(row["name"] or "").strip() or ticker
            market = str(row["market"] or "").strip().upper()
            output.append({
                "ticker": ticker,
                "name": name,
                "market": market,
                "provider_ticker": resolve_provider_ticker(ticker=ticker, ticker_full="", market=market),
            })
            seen.add(key)

    output.sort(key=lambda item: (str(item.get("name") or ""), str(item.get("ticker") or "")))
    return output

def _existing_event(
    connection: sqlite3.Connection,
    ticker: str,
    event_type: str,
    event_date: str,
):
    return connection.execute(
        """
        SELECT id, source
        FROM calendar_events
        WHERE ticker=? AND event_type=? AND event_date=?
        LIMIT 1
        """,
        (ticker, event_type, event_date),
    ).fetchone()


# RC1.13.0a.1 — Event Date Reconciliation
_YFINANCE_EARNINGS_EVENT = "RAPORT — WYNIKI"
_YFINANCE_EVENT_SHIFT_DAYS = 45


def _reconcilable_yfinance_earnings_event(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    event_type: str,
    event_date: str,
    source: str,
):
    if (
        str(source or "").strip().upper() != "YFINANCE"
        or event_type != _YFINANCE_EARNINGS_EVENT
    ):
        return None

    return connection.execute(
        """
        SELECT *
        FROM calendar_events
        WHERE UPPER(ticker)=UPPER(?)
          AND event_type=?
          AND UPPER(source)='YFINANCE'
          AND status='PLANOWANE'
          AND event_date>=?
          AND ABS(julianday(event_date)-julianday(?))<=?
        ORDER BY ABS(julianday(event_date)-julianday(?)),id
        LIMIT 1
        """,
        (
            ticker,
            event_type,
            date.today().isoformat(),
            event_date,
            _YFINANCE_EVENT_SHIFT_DAYS,
            event_date,
        ),
    ).fetchone()


def reconcile_yfinance_earnings_duplicates(
    connection: sqlite3.Connection,
    *,
    max_shift_days: int = _YFINANCE_EVENT_SHIFT_DAYS,
) -> dict[str, Any]:
    rows = connection.execute(
        """
        SELECT *
        FROM calendar_events
        WHERE event_type=?
          AND UPPER(source)='YFINANCE'
          AND status='PLANOWANE'
          AND event_date>=?
        ORDER BY UPPER(ticker),event_date,id
        """,
        (_YFINANCE_EARNINGS_EVENT, date.today().isoformat()),
    ).fetchall()

    grouped: dict[str, list[Any]] = {}
    for row in rows:
        grouped.setdefault(str(row["ticker"] or "").upper(), []).append(row)

    reconciled = 0
    removed_ids: list[int] = []

    for ticker_rows in grouped.values():
        clusters: list[list[Any]] = []
        for row in ticker_rows:
            if not clusters:
                clusters.append([row])
                continue
            previous = clusters[-1][-1]
            previous_day = datetime.strptime(
                previous["event_date"], "%Y-%m-%d"
            ).date()
            current_day = datetime.strptime(
                row["event_date"], "%Y-%m-%d"
            ).date()
            if (current_day - previous_day).days <= int(max_shift_days):
                clusters[-1].append(row)
            else:
                clusters.append([row])

        for cluster in clusters:
            if len(cluster) < 2:
                continue
            winner = max(
                cluster,
                key=lambda row: (
                    str(row["updated_at"] or ""),
                    str(row["created_at"] or ""),
                    int(row["id"]),
                ),
            )
            for row in cluster:
                if int(row["id"]) == int(winner["id"]):
                    continue
                connection.execute(
                    "DELETE FROM calendar_events WHERE id=?",
                    (int(row["id"]),),
                )
                removed_ids.append(int(row["id"]))
                reconciled += 1

    if reconciled:
        connection.commit()

    return {"reconciled": reconciled, "removed_ids": removed_ids}


def upsert_event(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    company_name: str,
    event_type: str,
    event_date: str,
    payment_date: str = "",
    amount_per_share: float | None = None,
    currency: str = "",
    source: str = "AUTOMATYCZNIE",
    notes: str = "",
    reminder_days: int = 7,
) -> int:
    if not event_date:
        return 0

    existing = _existing_event(connection, ticker, event_type, event_date)
    if existing is None:
        existing = _reconcilable_yfinance_earnings_event(
            connection,
            ticker=ticker,
            event_type=event_type,
            event_date=event_date,
            source=source,
        )
    data = {
        "ticker": ticker,
        "company_name": company_name,
        "event_type": event_type,
        "event_date": event_date,
        "payment_date": payment_date,
        "amount_per_share": amount_per_share,
        "currency": currency,
        "reminder_days": reminder_days,
        "status": "PLANOWANE",
        "source": source,
        "notes": notes,
    }
    save_event(
        connection,
        data,
        event_id=int(existing["id"]) if existing else None,
    )
    if existing:
        return int(existing["id"])
    row = connection.execute("SELECT last_insert_rowid() AS id").fetchone()
    return int(row["id"] if row else 0)


def refresh_ticker_events(
    connection: sqlite3.Connection,
    item: dict[str, str],
) -> dict[str, Any]:
    ticker = item["ticker"]
    provider = item["provider_ticker"]
    if not provider:
        return {
            "ticker": ticker,
            "events": 0,
            "dividends": 0,
            "error": "brak tickera dostawcy",
        }

    stock = yf.Ticker(provider)
    events_count = 0
    dividends_count = 0
    errors = []

    try:
        calendar = stock.calendar
        if isinstance(calendar, pd.DataFrame):
            if len(calendar.columns) == 1:
                calendar_data = calendar.iloc[:, 0].to_dict()
            else:
                calendar_data = {}
                for column in calendar.columns:
                    value = calendar[column].dropna()
                    if not value.empty:
                        calendar_data[str(column)] = value.iloc[0]
        elif isinstance(calendar, dict):
            calendar_data = calendar
        else:
            calendar_data = {}

        for source_name, event_type in YF_EVENT_MAP.items():
            # REPORT_CALENDAR_FIX2: Yahoo earnings dates are not official GPW report dates.
            if str(item.get("market") or "").strip().upper() == "GPW" and source_name == "Earnings Date":
                continue
            value = calendar_data.get(source_name)
            if isinstance(value, (list, tuple)) and value:
                value = value[0]
            event_date = _date_string(value)
            if not event_date:
                continue
            upsert_event(
                connection,
                ticker=ticker,
                company_name=item["name"],
                event_type=event_type,
                event_date=event_date,
                source="YFINANCE",
                notes=f"Źródło: yfinance ({source_name})",
                reminder_days=7,
            )
            events_count += 1
    except Exception as exc:
        errors.append(f"kalendarz: {exc}")

    try:
        dividends = stock.dividends
        if dividends is not None and not dividends.empty:
            currency = ""
            try:
                currency = str(stock.fast_info.get("currency") or "")
            except Exception:
                pass

            start = pd.Timestamp(date.today() - timedelta(days=730))
            if dividends.index.tz is not None:
                start = start.tz_localize(dividends.index.tz)
            recent = dividends[dividends.index >= start]

            for timestamp, amount in recent.items():
                event_date = pd.Timestamp(timestamp).date().isoformat()
                amount_value = _float(amount)
                connection.execute(
                    """
                    INSERT INTO dividend_history_external(
                        ticker,company_name,ex_date,payment_date,
                        amount_per_share,currency,source,updated_at
                    ) VALUES(?,?,?,?,?,?,?,?)
                    ON CONFLICT(ticker,ex_date,source) DO UPDATE SET
                        company_name=excluded.company_name,
                        amount_per_share=excluded.amount_per_share,
                        currency=excluded.currency,
                        updated_at=excluded.updated_at
                    """,
                    (
                        ticker,
                        item["name"],
                        event_date,
                        "",
                        amount_value,
                        currency,
                        "YFINANCE",
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )
                dividends_count += 1

                if pd.Timestamp(timestamp).date() >= date.today():
                    upsert_event(
                        connection,
                        ticker=ticker,
                        company_name=item["name"],
                        event_type="DYWIDENDA — ODCIĘCIE",
                        event_date=event_date,
                        amount_per_share=amount_value,
                        currency=currency,
                        source="YFINANCE",
                        notes="Termin i kwota pobrane automatycznie.",
                        reminder_days=7,
                    )
                    events_count += 1
            connection.commit()
    except Exception as exc:
        errors.append(f"dywidendy: {exc}")

    return {
        "ticker": ticker,
        "events": events_count,
        "dividends": dividends_count,
        "error": " | ".join(errors),
    }



def _planned_report_event_for_ticker(connection: sqlite3.Connection, ticker: str):
    return connection.execute(
        """
        SELECT * FROM calendar_events
        WHERE UPPER(ticker)=UPPER(?)
          AND event_type='RAPORT — WYNIKI'
          AND status='PLANOWANE'
          AND event_date>=?
        ORDER BY event_date,id
        LIMIT 1
        """,
        (ticker, date.today().isoformat()),
    ).fetchone()


def _reconcile_superseded_gpw_dividend_events(connection, *, ticker, company_name, last_buy_with_right, payment_date, amount_per_share, today):
    """Remove only older orientational Bankier events superseded by a precise row."""
    precise = str(company_name or "").casefold()
    markers = ("rekomendac", "orientacyj", "orinetacyj")
    if any(m in precise for m in markers):
        return []
    rows = connection.execute(
        """
        SELECT id,company_name,event_type,event_date,payment_date,amount_per_share,notes
        FROM calendar_events
        WHERE UPPER(ticker)=UPPER(?) AND UPPER(source)=UPPER(?)
          AND status='PLANOWANE'
          AND event_type IN ('DYWIDENDA — PRAWO','DYWIDENDA — WYPŁATA')
          AND (event_date>=? OR COALESCE(payment_date,'')>=?)
        ORDER BY id
        """,
        (ticker, GPW_DIVIDEND_SOURCE, today, today),
    ).fetchall()
    stale = []
    for old in rows:
        label = (str(old["company_name"] or "") + " " + str(old["notes"] or "")).casefold()
        if not any(m in label for m in markers):
            continue
        try:
            same_amount = (
                amount_per_share is not None
                and old["amount_per_share"] is not None
                and abs(float(old["amount_per_share"]) - float(amount_per_share)) < 0.000001
            )
        except (TypeError, ValueError):
            same_amount = False
        if not same_amount:
            continue
        typ = str(old["event_type"] or "")
        ev = str(old["event_date"] or "")
        pay = str(old["payment_date"] or "")
        same_dates = (
            ev == last_buy_with_right and pay == payment_date
            if typ == "DYWIDENDA — PRAWO"
            else ev == payment_date and pay == payment_date
        )
        if not same_dates:
            stale.append(int(old["id"]))
    for event_id in stale:
        connection.execute("DELETE FROM calendar_events WHERE id=?", (event_id,))
    return stale


def _filter_superseded_orientational_gpw_dividend_rows(rows):
    """Drop orientational rows superseded by a precise row in the same payload."""
    markers = ("rekomendac", "orientacyj", "orinetacyj")

    def is_orientational(row):
        label = str(row.get("company_name") or "").casefold()
        return any(marker in label for marker in markers)

    precise_keys = set()
    for row in rows:
        if is_orientational(row):
            continue
        ticker = str(row.get("ticker") or "").strip().upper()
        amount = row.get("amount_per_share")
        if not ticker or amount is None:
            continue
        try:
            precise_keys.add((ticker, float(amount)))
        except (TypeError, ValueError):
            continue

    filtered = []
    suppressed = []
    for row in rows:
        ticker = str(row.get("ticker") or "").strip().upper()
        amount = row.get("amount_per_share")
        key = None
        if ticker and amount is not None:
            try:
                key = (ticker, float(amount))
            except (TypeError, ValueError):
                pass
        if is_orientational(row) and key in precise_keys:
            suppressed.append(row)
            continue
        filtered.append(row)
    return filtered, suppressed


def sync_gpw_dividend_calendar(
    connection: sqlite3.Connection,
    tracked: list[dict[str, str]],
    *,
    dividend_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    gpw_items = {
        str(item.get("ticker") or "").strip().upper(): item
        for item in tracked
        if str(item.get("market") or "").strip().upper() == "GPW"
        and str(item.get("ticker") or "").strip()
    }
    result = {
        "source": GPW_DIVIDEND_SOURCE,
        "tracked_gpw": len(gpw_items),
        "provider_rows": 0,
        "matched": 0,
        "events": 0,
        "reconciled": 0,
        "removed_ids": [],
        "errors": [],
        "all_gpw": True,
    }
    rows = list(dividend_rows) if dividend_rows is not None else fetch_gpw_dividend_calendar()
    result["provider_rows"] = len(rows)
    rows, suppressed_rows = _filter_superseded_orientational_gpw_dividend_rows(rows)
    result["suppressed_orientational"] = len(suppressed_rows)
    today = date.today().isoformat()
    for row in rows:
        ticker = str(row.get("ticker") or "").strip().upper()
        if not ticker:
            continue
        last_buy_with_right = str(row.get("last_buy_with_right") or "").strip()
        payment_date = str(row.get("payment_date") or "").strip()
        amount_per_share = row.get("amount_per_share")
        status = str(row.get("status") or "").strip()
        company_name = str(gpw_items.get(ticker, {}).get("name") or row.get("company_name") or ticker)
        if ticker in gpw_items:
            result["matched"] += 1
        note = (
            f"Źródło: Bankier — kalendarz dywidend GPW. Status: {status or 'brak'}. "
            "Dzień dywidendy źródła oznacza ostatni dzień z prawem do nabycia dywidendy; "
            "Inwestor nie wylicza ex-date przez odejmowanie/dodawanie dni kalendarzowych."
        )
        try:
            removed_ids = _reconcile_superseded_gpw_dividend_events(
                connection, ticker=ticker, company_name=company_name,
                last_buy_with_right=last_buy_with_right, payment_date=payment_date,
                amount_per_share=amount_per_share, today=today,
            )
            result["reconciled"] += len(removed_ids)
            result["removed_ids"].extend(removed_ids)
            if last_buy_with_right and last_buy_with_right >= today:
                upsert_event(
                    connection, ticker=ticker, company_name=company_name,
                    event_type="DYWIDENDA — PRAWO", event_date=last_buy_with_right,
                    payment_date=payment_date, amount_per_share=amount_per_share,
                    currency=str(row.get("currency") or "PLN"),
                    source=GPW_DIVIDEND_SOURCE, notes=note, reminder_days=7,
                )
                result["events"] += 1
            if payment_date and payment_date >= today:
                upsert_event(
                    connection, ticker=ticker, company_name=company_name,
                    event_type="DYWIDENDA — WYPŁATA", event_date=payment_date,
                    payment_date=payment_date, amount_per_share=amount_per_share,
                    currency=str(row.get("currency") or "PLN"),
                    source=GPW_DIVIDEND_SOURCE, notes=note, reminder_days=7,
                )
                result["events"] += 1
        except Exception as exc:
            result["errors"].append(f"{ticker}: {exc}")
    connection.commit()
    return result


def sync_gpw_financial_calendar(
    connection: sqlite3.Connection,
    tracked: list[dict[str, str]],
    *,
    calendar_rows: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    gpw_items = {
        str(item.get("ticker") or "").strip().upper(): item
        for item in tracked
        if str(item.get("market") or "").strip().upper() == "GPW"
        and str(item.get("ticker") or "").strip()
    }
    if not gpw_items:
        return {
            "source": GPW_CALENDAR_SOURCE,
            "tracked_gpw": 0,
            "provider_rows": 0,
            "inserted": 0,
            "exact_existing": 0,
            "existing_planned": 0,
            "errors": [],
        }

    rows = list(calendar_rows) if calendar_rows is not None else fetch_gpw_financial_calendar()
    inserted = 0
    exact_existing = 0
    existing_planned = 0
    errors = []

    for row in rows:
        ticker = str(row.get("ticker") or "").strip().upper()
        if ticker not in gpw_items:
            continue
        event_date = str(row.get("event_date") or "").strip()
        if not event_date or event_date < date.today().isoformat():
            continue

        item = gpw_items[ticker]
        report_type = str(row.get("report_type") or "").strip()
        company_name = str(row.get("company_name") or item.get("name") or ticker)
        canonical_notes = (
            "Źródło: Strefa Inwestorów — kalendarz raportów GPW"
            + (f" ({report_type})" if report_type else "")
            + ". Fallback, gdy brak terminu raportu w bieżącym kalendarzu."
        )

        exact_event = _existing_event(connection, ticker, "RAPORT — WYNIKI", event_date)
        if exact_event is not None:
            exact_source = str(exact_event["source"] or "").strip().upper()
            if exact_source == "YFINANCE":
                connection.execute(
                    "UPDATE calendar_events SET company_name=?,source=?,notes=?,reminder_days=7,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                    (company_name, GPW_CALENDAR_SOURCE, canonical_notes, int(exact_event["id"])),
                )
                connection.commit()
            exact_existing += 1
            continue

        planned_report = _planned_report_event_for_ticker(connection, ticker)
        if planned_report is not None:
            planned_source = str(planned_report["source"] or "").strip().upper()
            if planned_source == "YFINANCE":
                connection.execute(
                    "UPDATE calendar_events SET company_name=?,event_date=?,source=?,notes=?,reminder_days=7,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                    (company_name, event_date, GPW_CALENDAR_SOURCE, canonical_notes, int(planned_report["id"])),
                )
                connection.commit()
                existing_planned += 1
                continue
            existing_planned += 1
            continue
        try:
            upsert_event(
                connection,
                ticker=ticker,
                company_name=company_name,
                event_type="RAPORT — WYNIKI",
                event_date=event_date,
                source=GPW_CALENDAR_SOURCE,
                notes=canonical_notes,
                reminder_days=7,
            )
            inserted += 1
        except Exception as exc:
            errors.append(f"{ticker}: {exc}")

    return {
        "source": GPW_CALENDAR_SOURCE,
        "tracked_gpw": len(gpw_items),
        "provider_rows": len(rows),
        "inserted": inserted,
        "exact_existing": exact_existing,
        "existing_planned": existing_planned,
        "errors": errors,
    }

def refresh_all_events(
    connection: sqlite3.Connection,
) -> dict[str, Any]:
    details = []
    events = 0
    dividends = 0
    errors = []
    tracked = tracked_tickers(connection)

    for item in tracked:
        result = refresh_ticker_events(connection, item)
        details.append(result)
        events += int(result["events"])
        dividends += int(result["dividends"])
        if result["error"]:
            errors.append(f"{result['ticker']}: {result['error']}")

    gpw_calendar = {
        "source": GPW_CALENDAR_SOURCE,
        "tracked_gpw": 0,
        "provider_rows": 0,
        "inserted": 0,
        "exact_existing": 0,
        "existing_planned": 0,
        "errors": [],
    }
    try:
        gpw_calendar = sync_gpw_financial_calendar(connection, tracked)
        events += int(gpw_calendar["inserted"])
        errors.extend(f"GPW calendar: {message}" for message in gpw_calendar["errors"])
    except Exception as exc:
        errors.append(f"GPW calendar: {exc}")

    gpw_dividends = {
        "source": GPW_DIVIDEND_SOURCE,
        "tracked_gpw": 0,
        "provider_rows": 0,
        "matched": 0,
        "events": 0,
        "errors": [],
    }
    try:
        gpw_dividends = sync_gpw_dividend_calendar(connection, tracked)
        events += int(gpw_dividends["events"])
        errors.extend(f"GPW dividends: {message}" for message in gpw_dividends["errors"])
    except Exception as exc:
        errors.append(f"GPW dividends: {exc}")


    gpw_dividend_history = {"source": "BANKIER", "years": [], "provider_rows": 0, "stored": 0, "errors": []}
    try:
        gpw_dividend_history = sync_gpw_dividend_history(connection, years=maintenance_years())
        errors.extend(f"GPW dividend history: {message}" for message in gpw_dividend_history["errors"])
    except Exception as exc:
        errors.append(f"GPW dividend history: {exc}")

    mark_past_events(connection)
    return {
        "tickers": len(details),
        "events": events,
        "dividends": dividends,
        "errors": errors,
        "details": details,
        "gpw_calendar": gpw_calendar,
        "gpw_dividends": gpw_dividends,
        "gpw_dividend_history": gpw_dividend_history,
    }


def mark_past_events(connection: sqlite3.Connection) -> int:
    cursor = connection.execute(
        """
        UPDATE calendar_events
        SET status='PO TERMINIE',updated_at=?
        WHERE event_date<?
          AND status='PLANOWANE'
        """,
        (
            datetime.now().isoformat(timespec="seconds"),
            date.today().isoformat(),
        ),
    )
    connection.commit()
    return int(cursor.rowcount)


def event_center(
    connection: sqlite3.Connection,
    days_from: int = -3650,
    days_to: int = 30,
    holdings_only: bool = False,
) -> list[dict[str, Any]]:
    start_date = (date.today() + timedelta(days=days_from)).isoformat()
    end_date = (date.today() + timedelta(days=days_to)).isoformat()
    params: list[Any] = [start_date, end_date]

    sql = """
        SELECT e.*,
               CASE WHEN p.ticker IS NOT NULL THEN 1 ELSE 0 END AS in_portfolio,
               CASE WHEN w.ticker IS NOT NULL THEN 1 ELSE 0 END AS in_watchlist
        FROM calendar_events e
        LEFT JOIN (
            SELECT ticker,
                   SUM(CASE WHEN side='BUY' THEN quantity ELSE -quantity END) qty
            FROM trades
            GROUP BY ticker
            HAVING qty>0
        ) p ON p.ticker=e.ticker
        LEFT JOIN watchlist w ON w.ticker=e.ticker AND w.enabled=1
        WHERE e.event_date BETWEEN ? AND ?
    """
    if holdings_only:
        sql += " AND p.ticker IS NOT NULL"
    sql += " ORDER BY e.event_date,e.ticker,e.event_type"

    rows = connection.execute(sql, params).fetchall()
    # REPORT_CALENDAR_FIX2: hide historical Yahoo GPW earnings estimates,
    # without deleting calendar records or affecting other Yahoo event types.
    gpw_tickers = set()
    instrument_tables = {str(r[0]) for r in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()}
    if "instruments" in instrument_tables:
        gpw_tickers.update(str(r[0]).strip().upper() for r in connection.execute(
            "SELECT ticker FROM instruments WHERE UPPER(COALESCE(market,''))='GPW'"
        ).fetchall() if r[0])
    if "watchlist" in instrument_tables:
        watchlist_cols = {str(r[1]) for r in connection.execute("PRAGMA table_info(watchlist)").fetchall()}
        if "market" in watchlist_cols:
            gpw_tickers.update(str(r[0]).strip().upper() for r in connection.execute(
                "SELECT ticker FROM watchlist WHERE UPPER(COALESCE(market,''))='GPW'"
            ).fetchall() if r[0])
    rows = [r for r in rows if not (
        str(r["source"] or "").strip().upper() == "YFINANCE"
        and str(r["event_type"] or "").strip().upper() == "RAPORT — WYNIKI"
        and str(r["ticker"] or "").strip().upper() in gpw_tickers
    )]
    output = []
    for row in rows:
        event_day = datetime.strptime(row["event_date"], "%Y-%m-%d").date()
        days = (event_day - date.today()).days
        item = dict(row)
        item["days"] = days
        if days < 0:
            item["urgency"] = "PO TERMINIE"
        elif days == 0:
            item["urgency"] = "DZISIAJ"
        elif days <= int(row["reminder_days"]):
            item["urgency"] = f"ZA {days} DNI"
        else:
            item["urgency"] = ""
        output.append(item)
    return output


def event_summary(connection: sqlite3.Connection) -> dict[str, Any]:
    events = event_center(connection, -3650, 30, False)
    today_count = sum(item["days"] == 0 for item in events)
    week_count = sum(0 <= item["days"] <= 7 for item in events)
    month_count = sum(0 <= item["days"] <= 30 for item in events)
    portfolio_count = sum(
        0 <= item["days"] <= 30 and item["in_portfolio"]
        for item in events
    )
    overdue = sum(item["days"] < 0 for item in events)
    return {
        "today": today_count,
        "week": week_count,
        "month": month_count,
        "portfolio": portfolio_count,
        "overdue": overdue,
    }


_DIVIDEND_RATE_RE = re.compile(
    r"(?P<currency>[A-Z]{3})\s+(?P<rate>[0-9]+(?:[.,][0-9]+)?)\s*/\s*SHR",
    re.IGNORECASE,
)


def _rate_from_comment(comment: str) -> tuple[str, float]:
    match = _DIVIDEND_RATE_RE.search(comment or "")
    if not match:
        return "", 0.0
    return (
        match.group("currency").upper(),
        _float(match.group("rate").replace(",", ".")),
    )


def broker_dividend_register(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT operation_time,ticker,instrument,operation_type,
               amount,currency,account_type,comment
        FROM cash_operations
        WHERE operation_type IN ('Dividend','Withholding tax')
        ORDER BY operation_time,ticker,operation_type
        """
    ).fetchall()

    grouped: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in rows:
        event_date = str(row["operation_time"])[:10]
        key = (event_date, row["ticker"] or "", row["account_type"] or "")
        item = grouped.setdefault(
            key,
            {
                "date": event_date,
                "ticker": row["ticker"] or "",
                "company": row["instrument"] or row["ticker"] or "",
                "account_type": row["account_type"] or "",
                "gross": 0.0,
                "tax": 0.0,
                "net": 0.0,
                "currency": row["currency"] or "",
                "rate_per_share": 0.0,
                "shares_estimated": 0.0,
            },
        )
        amount = _float(row["amount"])
        if row["operation_type"] == "Dividend":
            item["gross"] += amount
            comment_currency, rate = _rate_from_comment(row["comment"])
            if rate > 0:
                item["rate_per_share"] = rate
                if comment_currency:
                    item["currency"] = comment_currency
        else:
            item["tax"] += amount

    output = []
    for item in grouped.values():
        item["net"] = item["gross"] + item["tax"]
        if item["rate_per_share"] > 0:
            item["shares_estimated"] = item["gross"] / item["rate_per_share"]
        output.append(item)
    output.sort(key=lambda item: (item["date"], item["ticker"]), reverse=True)
    return output


def dividend_summary(connection: sqlite3.Connection) -> dict[str, Any]:
    rows = broker_dividend_register(connection)
    gross = sum(item["gross"] for item in rows if item["currency"] == "PLN")
    tax = sum(item["tax"] for item in rows if item["currency"] == "PLN")
    net = sum(item["net"] for item in rows if item["currency"] == "PLN")

    current_year = str(date.today().year)
    year_net = sum(
        item["net"]
        for item in rows
        if item["date"].startswith(current_year) and item["currency"] == "PLN"
    )
    companies = len({item["ticker"] for item in rows if item["ticker"]})
    return {
        "gross_pln": gross,
        "tax_pln": tax,
        "net_pln": net,
        "year_net_pln": year_net,
        "payments": len(rows),
        "companies": companies,
    }


def external_dividends(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT ticker,company_name,ex_date,payment_date,
               amount_per_share,currency,source,updated_at
        FROM dividend_history_external
        ORDER BY ex_date DESC,ticker
        LIMIT 1000
        """
    ).fetchall()


def upcoming_event_alerts(connection: sqlite3.Connection):
    return [
        item
        for item in event_center(connection, 0, 30, False)
        if item["days"] <= int(item["reminder_days"])
    ]
