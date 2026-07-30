
from datetime import datetime
import yfinance as yf
from app.market.provider_tickers import resolve_provider_ticker
from app.config import load_config
from app.core.services.manual_valuation_snapshot import refresh_manual_valuation_snapshots

def provider_ticker(ticker: str, ticker_full: str = "", market: str = "") -> str:
    return resolve_provider_ticker(ticker, ticker_full, market)

def latest_price(symbol):
    hist=yf.Ticker(symbol).history(period="5d",interval="1d",auto_adjust=False)
    if hist.empty:
        return None
    close=hist["Close"].dropna()
    return float(close.iloc[-1]) if not close.empty else None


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


def refresh_all(conn):
    now=datetime.now().isoformat(timespec="seconds")
    updated=0; failed=[]
    updated_tickers=set()
    for item in load_quote_targets(conn):
        symbol=provider_ticker(item["ticker"],item["ticker_full"],item["market"])
        try:
            price=latest_price(symbol)
            if not price:
                failed.append(f"{item['ticker']} → {symbol}")
                continue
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
        "updated": updated,
        "failed": failed,
        "manual_snapshots": manual_result["created"],
    }
