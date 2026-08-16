
from csv import DictReader
from datetime import date, datetime, timedelta
from io import StringIO
from math import sqrt
from time import monotonic
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import yfinance as yf
from app.market.provider_tickers import resolve_provider_ticker
from app.config import load_config
from app.core.services.manual_valuation_snapshot import refresh_manual_valuation_snapshots


_HISTORY_CACHE = {}
_HISTORY_CACHE_TTL = 900.0
_STOOQ_CACHE = {}
_STOOQ_CACHE_TTL = 900.0

def provider_ticker(ticker: str, ticker_full: str = "", market: str = "") -> str:
    return resolve_provider_ticker(ticker, ticker_full, market)

def latest_price(symbol):
    hist = history(
        symbol,
        period="5d",
        interval="1d",
        auto_adjust=False,
    )
    if hist.empty:
        return None
    close = hist["Close"].dropna()
    return float(close.iloc[-1]) if not close.empty else None




def history(
    symbol,
    *,
    period="3mo",
    interval="1d",
    auto_adjust=False,
    use_cache=True,
):
    """Return provider history with a short in-memory cache."""
    cache_key = (
        str(symbol or "").strip(),
        str(period or "3mo"),
        str(interval or "1d"),
        bool(auto_adjust),
    )
    now = monotonic()

    if use_cache:
        cached = _HISTORY_CACHE.get(cache_key)
        if cached is not None:
            timestamp, frame = cached
            if now - timestamp < _HISTORY_CACHE_TTL:
                return frame.copy()

    frame = yf.Ticker(cache_key[0]).history(
        period=cache_key[1],
        interval=cache_key[2],
        auto_adjust=cache_key[3],
    )

    if use_cache:
        _HISTORY_CACHE[cache_key] = (now, frame.copy())

    return frame


def clear_history_cache():
    """Clear cached provider history. Mainly useful in tests."""
    _HISTORY_CACHE.clear()
    _STOOQ_CACHE.clear()


def stooq_history(
    symbol="wig20",
    *,
    days=120,
    use_cache=True,
    opener=urlopen,
):
    """Return daily Stooq rows parsed from the public CSV endpoint."""
    symbol_name = str(symbol or "wig20").strip().lower()
    end = date.today()
    start = end - timedelta(days=max(30, int(days or 120)))
    cache_key = (symbol_name, start.isoformat(), end.isoformat())
    now = monotonic()

    if use_cache:
        cached = _STOOQ_CACHE.get(cache_key)
        if cached is not None:
            timestamp, rows = cached
            if now - timestamp < _STOOQ_CACHE_TTL:
                return [dict(row) for row in rows]

    query = urlencode(
        {
            "s": symbol_name,
            "d1": start.strftime("%Y%m%d"),
            "d2": end.strftime("%Y%m%d"),
            "i": "d",
        }
    )
    request = Request(
        f"https://stooq.pl/q/d/l/?{query}",
        headers={
            "User-Agent": (
                "Mozilla/5.0 Inwestor/5.0 "
                "(market-context; historical benchmark)"
            )
        },
    )

    with opener(request, timeout=15) as response:
        payload = response.read().decode("utf-8-sig", errors="replace")

    rows = []
    for raw in DictReader(StringIO(payload)):
        close_value = raw.get("Zamkniecie") or raw.get("Close")
        date_value = raw.get("Data") or raw.get("Date")
        try:
            close = float(str(close_value).replace(",", "."))
        except (TypeError, ValueError):
            continue
        if close <= 0:
            continue
        rows.append(
            {
                "date": str(date_value or "").strip(),
                "close": close,
            }
        )

    rows.sort(key=lambda item: item["date"])

    if use_cache:
        _STOOQ_CACHE[cache_key] = (
            now,
            [dict(row) for row in rows],
        )

    return rows


def _snapshot_from_closes(
    closes,
    *,
    benchmark,
    symbol,
    source,
):
    normalized = [
        float(value)
        for value in closes
        if float(value) > 0
    ]
    if len(normalized) < 2:
        return None

    current = normalized[-1]
    previous = normalized[-2]
    base_20 = (
        normalized[-21]
        if len(normalized) >= 21
        else normalized[0]
    )

    change_1d_pct = (current / previous - 1.0) * 100.0
    change_20d_pct = (current / base_20 - 1.0) * 100.0

    returns = [
        right / left - 1.0
        for left, right in zip(normalized, normalized[1:])
        if left > 0
    ]

    volatility_pct = None
    if len(returns) >= 2:
        mean = sum(returns) / len(returns)
        variance = sum(
            (value - mean) ** 2
            for value in returns
        ) / (len(returns) - 1)
        volatility_pct = sqrt(variance) * sqrt(252.0) * 100.0

    return {
        "benchmark": str(benchmark or "").strip().upper(),
        "symbol": str(symbol or "").strip(),
        "current_price": current,
        "change_1d_pct": change_1d_pct,
        "change_20d_pct": change_20d_pct,
        "volatility_pct": volatility_pct,
        "source": str(source or "").strip().upper(),
    }



def wig20_breadth_snapshot(
    *,
    period="3mo",
    use_cache=True,
    moving_average_days=20,
    min_coverage_ratio=0.75,
):
    """Build real WIG20 breadth from current WIG20 constituents."""
    from app.data.watchlist_groups.wig20 import WIG20

    total_constituents = len(WIG20.companies)
    advances = 0
    declines = 0
    unchanged = 0
    above_ma = 0
    valid_direction = 0
    valid_ma = 0
    failed = []
    ma_days = max(2, int(moving_average_days or 20))

    for company in WIG20.companies:
        ticker = str(company.ticker or "").strip().upper()
        market = str(company.market or "GPW").strip().upper()
        symbol = provider_ticker(ticker, "", market)
        try:
            frame = history(
                symbol,
                period=period,
                interval="1d",
                auto_adjust=False,
                use_cache=use_cache,
            )
        except Exception:
            failed.append(ticker)
            continue

        if frame is None or frame.empty or "Close" not in frame:
            failed.append(ticker)
            continue

        closes = []
        for value in frame["Close"].dropna().tolist():
            try:
                number = float(value)
            except (TypeError, ValueError):
                continue
            if number > 0:
                closes.append(number)

        if len(closes) < 2:
            failed.append(ticker)
            continue

        previous = closes[-2]
        current = closes[-1]
        valid_direction += 1
        if current > previous:
            advances += 1
        elif current < previous:
            declines += 1
        else:
            unchanged += 1

        if len(closes) >= ma_days:
            average = sum(closes[-ma_days:]) / ma_days
            valid_ma += 1
            if current > average:
                above_ma += 1

    required = max(
        1,
        int(total_constituents * float(min_coverage_ratio or 0.75) + 0.999999),
    )
    coverage_count = valid_direction
    coverage_pct = (
        round(coverage_count / total_constituents * 100.0, 1)
        if total_constituents else 0.0
    )

    if coverage_count < required:
        return {
            "advances": None,
            "declines": None,
            "unchanged": None,
            "above_ma_pct": None,
            "breadth_source": "WIG20_CONSTITUENTS_INSUFFICIENT",
            "breadth_coverage_count": coverage_count,
            "breadth_total_count": total_constituents,
            "breadth_coverage_pct": coverage_pct,
            "breadth_required_count": required,
            "breadth_failed": failed,
        }

    above_ma_pct = (
        round(above_ma / valid_ma * 100.0, 2)
        if valid_ma >= required else None
    )

    return {
        "advances": advances,
        "declines": declines,
        "unchanged": unchanged,
        "above_ma_pct": above_ma_pct,
        "breadth_source": "YAHOO_FINANCE_WIG20_CONSTITUENTS",
        "breadth_coverage_count": coverage_count,
        "breadth_total_count": total_constituents,
        "breadth_coverage_pct": coverage_pct,
        "breadth_required_count": required,
        "breadth_failed": failed,
    }


def benchmark_snapshot(
    symbol="WIG20.WA",
    *,
    benchmark="WIG20",
    period="3mo",
    use_cache=True,
    stooq_symbol="wig20",
    proxy_symbol="ETFBW20TR.WA",
):
    """
    Build normalized benchmark statistics.

    Provider order:
    1. Yahoo Finance WIG20 index,
    2. Yahoo Finance Beta ETF WIG20TR proxy,
    3. None, allowing the caller to use FOUNDATION.

    The ETF fallback is explicitly marked as a proxy and must not be
    presented as the official WIG20 index history.
    """
    try:
        frame = history(
            symbol,
            period=period,
            interval="1d",
            auto_adjust=False,
            use_cache=use_cache,
        )
    except Exception:
        frame = None

    if frame is not None and not frame.empty and "Close" in frame:
        yahoo_closes = [
            float(value)
            for value in frame["Close"].dropna().tolist()
            if float(value) > 0
        ]
        result = _snapshot_from_closes(
            yahoo_closes,
            benchmark=benchmark,
            symbol=symbol,
            source="YAHOO_FINANCE",
        )
        if result is not None:
            return result

    try:
        proxy_frame = history(
            proxy_symbol,
            period=period,
            interval="1d",
            auto_adjust=False,
            use_cache=use_cache,
        )
    except Exception:
        proxy_frame = None

    if (
        proxy_frame is not None
        and not proxy_frame.empty
        and "Close" in proxy_frame
    ):
        proxy_closes = [
            float(value)
            for value in proxy_frame["Close"].dropna().tolist()
            if float(value) > 0
        ]
        proxy_result = _snapshot_from_closes(
            proxy_closes,
            benchmark=f"{benchmark}_PROXY",
            symbol=proxy_symbol,
            source="YAHOO_FINANCE_ETF_PROXY",
        )
        if proxy_result is not None:
            return proxy_result

    return None


def ensure_market_quotes_table(conn):
    """Ensure canonical market-scoped quote storage exists."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS market_quotes (
            market TEXT NOT NULL,
            ticker TEXT NOT NULL,
            provider_ticker TEXT NOT NULL DEFAULT '',
            quote_time TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL DEFAULT 0,
            currency TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (market, ticker)
        )
        """
    )


def upsert_market_quote(
    conn,
    *,
    market,
    ticker,
    provider_ticker_value,
    quote_time,
    price,
    currency,
    source="Yahoo Finance / yfinance",
):
    ensure_market_quotes_table(conn)
    normalized_market = str(market or "").strip().upper()
    normalized_ticker = str(ticker or "").strip().upper()
    if not normalized_market or not normalized_ticker:
        raise ValueError("market and ticker are required for canonical quote")

    conn.execute(
        """
        INSERT INTO market_quotes(
            market,ticker,provider_ticker,quote_time,price,currency,source
        )
        VALUES(?,?,?,?,?,?,?)
        ON CONFLICT(market,ticker) DO UPDATE SET
            provider_ticker=excluded.provider_ticker,
            quote_time=excluded.quote_time,
            price=excluded.price,
            currency=excluded.currency,
            source=excluded.source
        """,
        (
            normalized_market,
            normalized_ticker,
            str(provider_ticker_value or ""),
            str(quote_time or ""),
            float(price or 0),
            str(currency or "").strip().upper(),
            str(source or ""),
        ),
    )

def load_quote_targets(conn):
    """
    Return unique instruments that should receive market quotes.

    Portfolio instruments have priority over Watchlist rows when the same
    ticker exists in both sources.
    """
    return conn.execute(
        """
        SELECT
            ticker,
            ticker_full,
            market,
            currency
        FROM instruments

        UNION ALL

        SELECT
            w.ticker,
            '' AS ticker_full,
            w.market,
            w.currency
        FROM watchlist AS w
        WHERE w.enabled = 1
          AND NOT EXISTS (
              SELECT 1
              FROM instruments AS i
              WHERE i.ticker = w.ticker
          )

        ORDER BY ticker
        """
    ).fetchall()


def refresh_all(conn, *, market=None):
    now=datetime.now().isoformat(timespec="seconds")
    updated=0; failed=[]
    updated_tickers=set()
    selected_market = str(market or "").strip().upper()
    targets = [
        item for item in load_quote_targets(conn)
        if not selected_market or str(item["market"] or "").strip().upper() == selected_market
    ]
    for item in targets:
        symbol=provider_ticker(item["ticker"],item["ticker_full"],item["market"])
        try:
            price=latest_price(symbol)
            if not price:
                failed.append(f"{item['ticker']} → {symbol}")
                continue
            upsert_market_quote(
                conn,
                market=item["market"],
                ticker=item["ticker"],
                provider_ticker_value=symbol,
                quote_time=now,
                price=price,
                currency=item["currency"],
            )
            # Legacy compatibility for market-unaware consumers.
            conn.execute("""
                INSERT INTO quotes(ticker,provider_ticker,quote_time,price,currency,source)
                VALUES(?,?,?,?,?,'Yahoo Finance / yfinance')
                ON CONFLICT(ticker) DO UPDATE SET
                    provider_ticker=excluded.provider_ticker,
                    quote_time=excluded.quote_time,
                    price=excluded.price,
                    currency=excluded.currency,
                    source=excluded.source
            """,(item["ticker"],symbol,now,price,item["currency"]))
            updated+=1
            updated_tickers.add(item["ticker"])
        except Exception:
            failed.append(f"{item['ticker']} → {symbol}")

    for pair,symbol in {"USDPLN":"PLN=X","EURPLN":"EURPLN=X"}.items():
        try:
            rate=latest_price(symbol)
            if rate:
                conn.execute("""
                    INSERT INTO fx_rates(pair,quote_time,rate,source)
                    VALUES(?,?,?,'Yahoo Finance / yfinance')
                    ON CONFLICT(pair) DO UPDATE SET
                        quote_time=excluded.quote_time,
                        rate=excluded.rate,
                        source=excluded.source
                """,(pair,now,rate))
        except Exception:
            failed.append(f"{pair} → {symbol}")
    manual_result = refresh_manual_valuation_snapshots(
        conn,
        tickers=updated_tickers,
    )

    conn.commit()
    return {
        "targets": len(targets),
        "updated": updated,
        "failed": failed,
        "manual_snapshots": manual_result["created"],
    }
