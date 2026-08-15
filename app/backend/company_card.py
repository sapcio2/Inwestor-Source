from __future__ import annotations

from math import ceil
import sqlite3
from typing import Any

import pandas as pd

from app.market.quotes import history, provider_ticker
from app.market.technical import add_indicators, summary

_ALLOWED_PERIODS = {
    "1w": ("5d", None),
    "1m": ("1mo", None),
    "3m": ("3mo", None),
    "6m": ("6mo", None),
    "1y": ("1y", None),
    "3y": ("5y", 3 * 366),
    "5y": ("5y", None),
    "max": ("max", None),
}


def _instrument(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")
    try:
        row = connection.execute(
            "SELECT * FROM instruments WHERE UPPER(market)=? AND UPPER(ticker)=? LIMIT 1",
            (market, ticker),
        ).fetchone()
    except sqlite3.OperationalError:
        row = None
    if row is None:
        alternatives = connection.execute(
            """
            SELECT DISTINCT UPPER(market) AS market
            FROM instruments
            WHERE UPPER(ticker)=?
              AND TRIM(COALESCE(market, '')) <> ''
            ORDER BY UPPER(market)
            """,
            (ticker,),
        ).fetchall()

        available_markets = []
        for alternative in alternatives:
            if isinstance(alternative, sqlite3.Row):
                value = str(alternative["market"] or "").strip().upper()
            else:
                value = str(alternative[0] or "").strip().upper()
            if value and value not in available_markets:
                available_markets.append(value)

        if available_markets:
            if len(available_markets) == 1:
                raise ValueError(
                    f"{ticker} nie znaleziono na {market}. "
                    f"Instrument jest dostępny na rynku {available_markets[0]}."
                )
            raise ValueError(
                f"{ticker} nie znaleziono na {market}. "
                f"Instrument jest dostępny na rynkach: {', '.join(available_markets)}."
            )

        raise ValueError(f"Nie znaleziono instrumentu {ticker}.")
    data = dict(row) if isinstance(row, sqlite3.Row) else {}
    return {
        "market": market,
        "ticker": ticker,
        "name": str(data.get("name") or ticker),
        "ticker_full": str(data.get("ticker_full") or data.get("provider_ticker") or ""),
        "currency": str(data.get("currency") or ("PLN" if market == "GPW" else "USD")),
    }


def _clean_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(number):
        return None
    return round(number, 6)


def _points(frame: pd.DataFrame) -> list[dict[str, Any]]:
    if frame.empty:
        return []
    stride = max(1, ceil(len(frame) / 1200))
    selected = frame.iloc[::stride].copy()
    if selected.index[-1] != frame.index[-1]:
        selected = pd.concat([selected, frame.iloc[[-1]]])
    result=[]
    for index,row in selected.iterrows():
        stamp=index.isoformat() if hasattr(index,'isoformat') else str(index)
        result.append({
            'date': stamp[:10],
            'close': _clean_number(row.get('Close')),
            'ema20': _clean_number(row.get('EMA20')),
            'ema50': _clean_number(row.get('EMA50')),
            'ema200': _clean_number(row.get('EMA200')),
            'rsi': _clean_number(row.get('RSI14')),
        })
    return result


def company_card_history(connection: sqlite3.Connection, *, market: str, ticker: str, period: str='6m') -> dict[str, Any]:
    selected_period=str(period or '6m').strip().lower()
    if selected_period not in _ALLOWED_PERIODS:
        raise ValueError('period must be one of: 1w, 1m, 3m, 6m, 1y, 3y, 5y, max')
    instrument=_instrument(connection,market,ticker)
    provider_period,trim_days=_ALLOWED_PERIODS[selected_period]
    symbol=provider_ticker(instrument['ticker'],instrument['ticker_full'],instrument['market'])
    frame=history(symbol,period=provider_period,interval='1d')
    if frame is None or frame.empty:
        raise ValueError(f"Brak historii notowań dla {instrument['market']}:{instrument['ticker']}.")
    frame=frame.copy()
    if trim_days is not None:
        end=pd.Timestamp(frame.index.max()); start=end-pd.Timedelta(days=trim_days); frame=frame[frame.index>=start]
    frame=add_indicators(frame)
    if frame.empty:
        raise ValueError('Brak danych po obliczeniu wskaźników technicznych.')
    info=summary(frame)
    closes=pd.to_numeric(frame['Close'],errors='coerce').dropna()
    first=float(closes.iloc[0]); last=float(closes.iloc[-1]); change=last-first; change_pct=(change/first*100.0) if first else 0.0
    return {
        'market':instrument['market'],'ticker':instrument['ticker'],'name':instrument['name'],'currency':instrument['currency'],
        'provider_ticker':symbol,'period':selected_period,'source':'Yahoo Finance / yfinance',
        'statistics':{'start_price':round(first,6),'current_price':round(last,6),'change':round(change,6),'change_pct':round(change_pct,3),'minimum':round(float(closes.min()),6),'maximum':round(float(closes.max()),6),'observations':int(len(closes))},
        'technical':{'close':_clean_number(info.get('close')),'trend':str(info.get('trend') or '—'),'ema20':_clean_number(info.get('ema20')),'ema50':_clean_number(info.get('ema50')),'ema200':_clean_number(info.get('ema200')),'rsi':_clean_number(info.get('rsi')),'macd':_clean_number(info.get('macd')),'atr':_clean_number(info.get('atr')),'supports':[_clean_number(v) for v in info.get('supports',[]) if _clean_number(v) is not None],'resistances':[_clean_number(v) for v in info.get('resistances',[]) if _clean_number(v) is not None]},
        'points':_points(frame),
    }
