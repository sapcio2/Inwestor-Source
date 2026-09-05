from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
from typing import Any

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS instrument_price_history (
    market TEXT NOT NULL,
    ticker TEXT NOT NULL,
    provider_ticker TEXT NOT NULL,
    price_date TEXT NOT NULL,
    open_price REAL,
    high_price REAL,
    low_price REAL,
    close_price REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'YAHOO_FINANCE',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (market, ticker, price_date)
)
"""
INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_instrument_price_history_ticker_date
ON instrument_price_history(ticker, price_date)
"""

def ensure_price_history_table(connection: sqlite3.Connection) -> None:
    connection.execute(TABLE_SQL)
    columns = {
        str(row[1]).strip().lower()
        for row in connection.execute("PRAGMA table_info(instrument_price_history)")
    }
    # WEB_WATCHLIST_CHART_POPUP_FIX3_OHLC_SCHEMA
    for column in ("open_price", "high_price", "low_price"):
        if column not in columns:
            connection.execute(
                f"ALTER TABLE instrument_price_history ADD COLUMN {column} REAL"
            )
    connection.execute(INDEX_SQL)
    connection.commit()

def _text(value: Any) -> str:
    return str(value or "").strip()

def _market(value: Any) -> str:
    return _text(value).upper()

def _normalize_yahoo_provider_ticker(
    provider_ticker: str,
    *,
    ticker: str,
    market: str,
) -> str:
    provider = _text(provider_ticker).upper()
    ticker = _text(ticker).upper()
    market = _market(market)

    if market == "USA":
        # Legacy/Stooq-style symbols such as NVDA.US are invalid in Yahoo.
        if provider.endswith(".US"):
            provider = provider[:-3]
        resolved = provider or ticker
        # XTB/Inwestor uses GOOGC for Alphabet class C; Yahoo Finance uses GOOG.
        if resolved == "GOOGC":
            return "GOOG"
        return resolved

    if market == "GPW":
        base = provider or ticker
        if base.endswith(".PL"):
            base = base[:-3]
        if not base.endswith(".WA"):
            base = f"{base}.WA"
        return base

    return provider or ticker


def _provider_from_db(connection, *, ticker: str, market: str) -> str:
    ticker = _text(ticker).upper()
    market = _market(market)
    candidates = (
        ("market_intelligence_universe", "market=? AND ticker=?", (market, ticker)),
        ("market_quotes", "market=? AND ticker=?", (market, ticker)),
        ("instruments", "ticker=?", (ticker,)),
        ("quotes", "ticker=?", (ticker,)),
    )
    for table, where, params in candidates:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
            (table,),
        ).fetchone()
        if exists is None:
            continue
        cols = {str(row[1]) for row in connection.execute(f'PRAGMA table_info("{table}")')}
        if "provider_ticker" not in cols:
            continue
        try:
            row = connection.execute(
                f'SELECT provider_ticker FROM "{table}" WHERE {where} '
                "AND provider_ticker IS NOT NULL AND TRIM(provider_ticker)<>'' LIMIT 1",
                params,
            ).fetchone()
        except sqlite3.OperationalError:
            continue
        if row and _text(row[0]):
            return _normalize_yahoo_provider_ticker(
                _text(row[0]),
                ticker=ticker,
                market=market,
            )
    return _normalize_yahoo_provider_ticker(
        "",
        ticker=ticker,
        market=market,
    )

def resolve_instrument(connection, *, ticker: str, market: str = "") -> dict[str, str]:
    ticker = _text(ticker).upper()
    market = _market(market)
    if not ticker:
        raise ValueError("ticker is required")
    for table in ("market_intelligence_universe", "instruments"):
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
            (table,),
        ).fetchone()
        if exists is None:
            continue
        cols = {str(row[1]) for row in connection.execute(f'PRAGMA table_info("{table}")')}
        if not {"ticker", "market"}.issubset(cols):
            continue
        select = ["ticker", "market"]
        if "currency" in cols: select.append("currency")
        if "provider_ticker" in cols: select.append("provider_ticker")
        where, params = "ticker=?", (ticker,)
        if market:
            where, params = "ticker=? AND market=?", (ticker, market)
        row = connection.execute(
            f'SELECT {",".join(select)} FROM "{table}" WHERE {where} LIMIT 1', params
        ).fetchone()
        if row:
            data = dict(zip(select, row))
            resolved_market = _market(data.get("market")) or market
            provider = _normalize_yahoo_provider_ticker(
                _text(data.get("provider_ticker")) or _provider_from_db(
                    connection,
                    ticker=ticker,
                    market=resolved_market,
                ),
                ticker=ticker,
                market=resolved_market,
            )
            return {
                "ticker": ticker,
                "market": resolved_market,
                "currency": _text(data.get("currency")),
                "provider_ticker": provider,
            }
    resolved_market = market or "USA"
    return {
        "ticker": ticker,
        "market": resolved_market,
        "currency": "PLN" if resolved_market == "GPW" else "USD",
        "provider_ticker": _provider_from_db(
            connection, ticker=ticker, market=resolved_market
        ),
    }

def _fetch_yahoo_daily(provider_ticker: str, period: str = "5y") -> list[dict[str, Any]]:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("Brak pakietu yfinance w środowisku aplikacji.") from exc
    frame = yf.Ticker(provider_ticker).history(
        period=period, interval="1d", auto_adjust=False, actions=False
    )
    if frame is None or frame.empty:
        return []
    rows = []
    for index, row in frame.iterrows():
        try:
            close_value = float(row.get("Close"))
        except (TypeError, ValueError):
            continue
        if close_value != close_value or close_value <= 0:
            continue
        def _price(name: str):
            try:
                value = float(row.get(name))
            except (TypeError, ValueError):
                return None
            return value if value == value and value > 0 else None

        rows.append({
            "price_date": str(getattr(index, "date", lambda: index)()),
            "open_price": _price("Open"),
            "high_price": _price("High"),
            "low_price": _price("Low"),
            "close_price": close_value,
        })
    return rows

def save_daily_history(
    connection, *, market: str, ticker: str, provider_ticker: str,
    currency: str, rows: list[dict[str, Any]], source: str = "YAHOO_FINANCE"
) -> int:
    ensure_price_history_table(connection)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    saved = 0
    for row in rows:
        price_date = _text(row.get("price_date"))
        try:
            close_price = float(row.get("close_price"))
        except (TypeError, ValueError):
            continue
        if not price_date or close_price <= 0:
            continue
        def _optional_price(name: str):
            try:
                value = float(row.get(name))
            except (TypeError, ValueError):
                return None
            return value if value == value and value > 0 else None

        open_price = _optional_price("open_price")
        high_price = _optional_price("high_price")
        low_price = _optional_price("low_price")
        connection.execute("""
            INSERT INTO instrument_price_history(
              market,ticker,provider_ticker,price_date,
              open_price,high_price,low_price,close_price,
              currency,source,updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(market,ticker,price_date) DO UPDATE SET
              provider_ticker=excluded.provider_ticker,
              open_price=COALESCE(excluded.open_price,instrument_price_history.open_price),
              high_price=COALESCE(excluded.high_price,instrument_price_history.high_price),
              low_price=COALESCE(excluded.low_price,instrument_price_history.low_price),
              close_price=excluded.close_price,
              currency=excluded.currency,
              source=excluded.source,
              updated_at=excluded.updated_at
        """, (
            _market(market), _text(ticker).upper(), _text(provider_ticker),
            price_date, open_price, high_price, low_price, close_price,
            _text(currency).upper(), _text(source) or "YAHOO_FINANCE", now
        ))
        saved += 1
    connection.commit()
    return saved

def sync_instrument_history(
    connection, *, ticker: str, market: str = "", period: str = "5y"
) -> dict[str, Any]:
    if period not in {"1y", "2y", "5y", "10y", "max"}:
        raise ValueError(f"Unsupported period: {period}")
    instrument = resolve_instrument(connection, ticker=ticker, market=market)
    fetched = _fetch_yahoo_daily(instrument["provider_ticker"], period=period)
    saved = save_daily_history(
        connection,
        market=instrument["market"], ticker=instrument["ticker"],
        provider_ticker=instrument["provider_ticker"],
        currency=instrument["currency"], rows=fetched,
    )
    return {**instrument, "period": period, "fetched_count": len(fetched),
            "saved_count": saved, "source": "YAHOO_FINANCE"}

def read_instrument_history(
    connection, *, ticker: str, market: str = "", limit: int = 3000
) -> dict[str, Any]:
    ensure_price_history_table(connection)
    instrument = resolve_instrument(connection, ticker=ticker, market=market)
    safe_limit = max(1, min(10000, int(limit or 3000)))
    rows = connection.execute("""
        SELECT price_date,close_price
        FROM instrument_price_history
        WHERE market=? AND ticker=?
        ORDER BY price_date DESC LIMIT ?
    """, (instrument["market"], instrument["ticker"], safe_limit)).fetchall()
    ordered = list(reversed(rows))
    return {**instrument, "count": len(ordered),
            "items": [{"date": str(r[0]), "close": float(r[1])} for r in ordered]}
