from __future__ import annotations

from datetime import datetime
from pathlib import Path
import csv
import math
import sqlite3
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

from app.config import USER_SCANNER_PATH, load_config
from app.core.services.scanner_universe_import_service import (
    default_provider_ticker,
)
from app.core.services.watchlist_service import WatchlistService
from app.data.watchlist_groups import get_group, get_group_names

UNIVERSE_PATH = USER_SCANNER_PATH

UNIVERSE_HEADERS = [
    "ticker",
    "name",
    "market",
    "currency",
    "provider_ticker",
    "enabled",
]

DEFAULT_UNIVERSE = [
    ("ALE", "Allegro", "GPW", "PLN", "ALE.WA", 1),
    ("DNP", "Dino Polska", "GPW", "PLN", "DNP.WA", 1),
    ("CDR", "CD Projekt", "GPW", "PLN", "CDR.WA", 1),
    ("PKO", "PKO BP", "GPW", "PLN", "PKO.WA", 1),
    ("PEO", "Bank Pekao", "GPW", "PLN", "PEO.WA", 1),
    ("PZU", "PZU", "GPW", "PLN", "PZU.WA", 1),
    ("KGH", "KGHM", "GPW", "PLN", "KGH.WA", 1),
    ("LPP", "LPP", "GPW", "PLN", "LPP.WA", 1),
    ("OPL", "Orange Polska", "GPW", "PLN", "OPL.WA", 1),
    ("ACP", "Asseco Poland", "GPW", "PLN", "ACP.WA", 1),
    ("XTB", "XTB", "GPW", "PLN", "XTB.WA", 1),
    ("GPP", "Grupa Pracuj", "GPW", "PLN", "GPP.WA", 1),
    ("1AT", "Atal", "GPW", "PLN", "1AT.WA", 1),
    ("ENT", "Enter Air", "GPW", "PLN", "ENT.WA", 1),
    ("MAK", "Makarony Polskie", "GPW", "PLN", "MAK.WA", 1),
    ("EDL", "Editel Polska", "GPW", "PLN", "EDL.WA", 1),
    ("MBK", "mBank", "GPW", "PLN", "MBK.WA", 1),
    ("ING", "ING Bank Śląski", "GPW", "PLN", "ING.WA", 1),
    ("KTY", "Grupa Kęty", "GPW", "PLN", "KTY.WA", 1),
    ("TEN", "Ten Square Games", "GPW", "PLN", "TEN.WA", 1),
    ("BFT", "Benefit Systems", "GPW", "PLN", "BFT.WA", 1),
    ("WPL", "Wirtualna Polska", "GPW", "PLN", "WPL.WA", 1),
    ("MRC", "Mercator Medical", "GPW", "PLN", "MRC.WA", 1),
    ("GPW", "GPW", "GPW", "PLN", "GPW.WA", 1),
    ("DOM", "Dom Development", "GPW", "PLN", "DOM.WA", 1),
    ("PLW", "PlayWay", "GPW", "PLN", "PLW.WA", 1),
    ("11B", "11 bit studios", "GPW", "PLN", "11B.WA", 1),
    ("SPL", "Santander Bank Polska", "GPW", "PLN", "SPL.WA", 1),
    ("MSFT", "Microsoft", "USA", "USD", "MSFT", 1),
    ("GOOGL", "Alphabet", "USA", "USD", "GOOGL", 1),
    ("NVDA", "NVIDIA", "USA", "USD", "NVDA", 1),
    ("AMZN", "Amazon", "USA", "USD", "AMZN", 1),
]


def ensure_universe_file() -> Path:
    if UNIVERSE_PATH.exists():
        return UNIVERSE_PATH

    UNIVERSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with UNIVERSE_PATH.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(UNIVERSE_HEADERS)
        writer.writerows(DEFAULT_UNIVERSE)
    return UNIVERSE_PATH


def _normalize_universe_row(row: dict[str, object]) -> dict[str, str]:
    ticker = str(row.get("ticker", "") or "").strip().upper()
    name = str(row.get("name", "") or "").strip() or ticker
    market = str(row.get("market", "") or "").strip().upper()
    currency = str(row.get("currency", "") or "").strip().upper()
    provider_ticker = str(row.get("provider_ticker", "") or "").strip()
    enabled_value = str(row.get("enabled", "1") or "1").strip().lower()
    enabled = "1" if enabled_value in {"1", "true", "tak", "yes"} else "0"

    if not ticker:
        raise ValueError("Ticker nie może być pusty.")
    if not provider_ticker:
        raise ValueError(f"Ticker dostawcy nie może być pusty dla {ticker}.")

    return {
        "ticker": ticker,
        "name": name,
        "market": market,
        "currency": currency,
        "provider_ticker": provider_ticker,
        "enabled": enabled,
    }


def read_universe_all() -> list[dict[str, str]]:
    ensure_universe_file()
    with UNIVERSE_PATH.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file, delimiter=";")
        rows = []
        for raw_row in reader:
            try:
                rows.append(_normalize_universe_row(raw_row))
            except ValueError:
                continue
    return rows


def write_universe(rows: list[dict[str, object]]) -> Path:
    normalized = []
    seen = set()
    for row in rows:
        item = _normalize_universe_row(row)
        key = item["ticker"].upper()
        if key in seen:
            raise ValueError(f"Ticker {item['ticker']} występuje na liście więcej niż raz.")
        seen.add(key)
        normalized.append(item)

    normalized.sort(key=lambda item: (item["market"], item["name"].casefold(), item["ticker"]))
    UNIVERSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = UNIVERSE_PATH.with_suffix(".csv.tmp")
    with temporary_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=UNIVERSE_HEADERS, delimiter=";")
        writer.writeheader()
        writer.writerows(normalized)
    temporary_path.replace(UNIVERSE_PATH)
    return UNIVERSE_PATH


def read_universe() -> list[dict[str, str]]:
    return [
        {
            "ticker": row["ticker"],
            "name": row["name"],
            "market": row["market"],
            "currency": row["currency"],
            "provider_ticker": row["provider_ticker"],
        }
        for row in read_universe_all()
        if row["enabled"] == "1"
    ]


SCAN_PROFILE_ALL = "Wszystkie"
SCAN_PROFILE_GPW = "GPW"
SCAN_PROFILE_USA = "USA"
SCAN_PROFILE_WATCHLIST = "Aktywna Watchlista"


def get_scan_profile_names() -> tuple[str, ...]:
    return (
        SCAN_PROFILE_ALL,
        SCAN_PROFILE_GPW,
        SCAN_PROFILE_USA,
        *get_group_names(),
        SCAN_PROFILE_WATCHLIST,
    )


def _group_company_to_universe_row(company) -> dict[str, str]:
    ticker = str(company.ticker).strip().upper()
    market = str(company.market).strip().upper()
    return {
        "ticker": ticker,
        "name": str(company.name).strip() or ticker,
        "market": market,
        "currency": str(company.currency).strip().upper(),
        "provider_ticker": default_provider_ticker(ticker, market),
    }


def resolve_scan_universe(
    profile: str = SCAN_PROFILE_ALL,
    *,
    connection: sqlite3.Connection | None = None,
    user_id: int | None = None,
) -> list[dict[str, str]]:
    normalized_profile = str(profile or SCAN_PROFILE_ALL).strip()

    if normalized_profile == SCAN_PROFILE_ALL:
        return read_universe()

    if normalized_profile in {SCAN_PROFILE_GPW, SCAN_PROFILE_USA}:
        return [
            row
            for row in read_universe()
            if row["market"] == normalized_profile
        ]

    if normalized_profile == SCAN_PROFILE_WATCHLIST:
        if connection is not None and user_id is not None:
            table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='user_watchlist_settings' LIMIT 1"
            ).fetchone()
            if table is not None:
                rows = connection.execute(
                    """
                    SELECT w.ticker,COALESCE(w.name,w.ticker) AS name,w.market,w.currency
                    FROM watchlist w
                    JOIN user_watchlist_settings s
                      ON s.watchlist_id=w.id AND s.user_id=?
                    WHERE s.enabled=1
                    ORDER BY UPPER(w.market),UPPER(w.ticker)
                    """, (int(user_id),),
                ).fetchall()
                return [{
                    "ticker":str(r["ticker"]).strip().upper(),
                    "name":str(r["name"] or r["ticker"]).strip(),
                    "market":str(r["market"]).strip().upper(),
                    "currency":str(r["currency"]).strip().upper(),
                    "provider_ticker":default_provider_ticker(r["ticker"],r["market"]),
                } for r in rows]
        items = WatchlistService().get_items(enabled_only=True)
        return [
            {
                "ticker": str(item.ticker).strip().upper(),
                "name": (str(item.name).strip() or str(item.ticker).strip().upper()),
                "market": str(item.market).strip().upper(),
                "currency": str(item.currency).strip().upper(),
                "provider_ticker": default_provider_ticker(item.ticker,item.market),
            }
            for item in items
        ]

    definition = get_group(normalized_profile)
    return [
        _group_company_to_universe_row(company)
        for company in definition.companies
    ]


def scan_profile_size(profile: str, *, connection: sqlite3.Connection | None = None, user_id: int | None = None) -> int:
    return len(resolve_scan_universe(profile, connection=connection, user_id=user_id))


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def _atr(frame: pd.DataFrame, period: int = 14) -> pd.Series:
    previous_close = frame["Close"].shift(1)
    true_range = pd.concat(
        [
            frame["High"] - frame["Low"],
            (frame["High"] - previous_close).abs(),
            (frame["Low"] - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False).mean()


def _support_resistance(frame: pd.DataFrame) -> tuple[float, float]:
    recent = frame.tail(90)
    current = float(recent["Close"].iloc[-1])

    support_candidates = recent["Low"].rolling(10, center=True).min()
    resistance_candidates = recent["High"].rolling(10, center=True).max()

    supports = sorted(
        {
            round(float(value), 4)
            for value in support_candidates.dropna()
            if float(value) < current
        },
        reverse=True,
    )
    resistances = sorted(
        {
            round(float(value), 4)
            for value in resistance_candidates.dropna()
            if float(value) > current
        }
    )

    support = supports[0] if supports else float(recent["Low"].min())
    resistance = resistances[0] if resistances else float(recent["High"].max())
    return support, resistance


def _technical_score(
    close: float,
    ema20: float,
    ema50: float,
    ema200: float,
    rsi: float,
    macd: float,
    macd_signal: float,
    volume_ratio: float,
    distance_to_support: float,
) -> tuple[int, str]:
    score = 50

    if close > ema20:
        score += 7
    else:
        score -= 5

    if ema20 > ema50:
        score += 8
    else:
        score -= 6

    if ema50 > ema200:
        score += 10
    else:
        score -= 8

    if 35 <= rsi <= 60:
        score += 10
    elif rsi < 30:
        score += 7
    elif rsi > 75:
        score -= 12
    elif rsi > 68:
        score -= 6

    if macd > macd_signal:
        score += 8
    else:
        score -= 5

    if volume_ratio >= 1.5:
        score += 6
    elif volume_ratio >= 1.15:
        score += 3

    if 0 <= distance_to_support <= 3:
        score += 10
    elif distance_to_support <= 7:
        score += 5
    elif distance_to_support > 20:
        score -= 4

    score = max(0, min(100, round(score)))

    if score >= 80:
        signal = "MOCNY KANDYDAT"
    elif score >= 68:
        signal = "OBSERWUJ / KUP"
    elif score >= 55:
        signal = "OBSERWUJ"
    elif score >= 40:
        signal = "NEUTRALNIE"
    else:
        signal = "SŁABY / UNIKAJ"

    return score, signal


def _prepare_frame(raw: pd.DataFrame, symbol: str) -> pd.DataFrame:
    if raw.empty:
        return raw

    if isinstance(raw.columns, pd.MultiIndex):
        try:
            frame = raw.xs(symbol, axis=1, level=1)
        except (KeyError, ValueError):
            frame = raw.copy()
            frame.columns = frame.columns.get_level_values(0)
    else:
        frame = raw.copy()

    required = {"Open", "High", "Low", "Close", "Volume"}
    if not required.issubset(set(frame.columns)):
        return pd.DataFrame()

    return frame.dropna(subset=["Close"]).copy()


def run_scan(
    connection: sqlite3.Connection,
    period: str = "1y",
    profile: str = SCAN_PROFILE_ALL,
    *,
    user_id: int | None = None,
) -> dict[str, Any]:
    universe = resolve_scan_universe(profile, connection=connection, user_id=user_id)
    if not universe:
        raise ValueError("Lista skanera jest pusta.")

    symbols = [row["provider_ticker"] for row in universe]
    raw = yf.download(
        tickers=symbols,
        period=period,
        interval="1d",
        auto_adjust=False,
        progress=False,
        group_by="column",
        threads=True,
    )

    now = datetime.now().isoformat(timespec="seconds")
    results: list[dict[str, Any]] = []
    failed: list[str] = []

    for item in universe:
        symbol = item["provider_ticker"]
        frame = _prepare_frame(raw, symbol)
        if len(frame) < 55:
            failed.append(f"{item['ticker']} → {symbol}")
            continue

        close_series = frame["Close"]
        frame["EMA20"] = close_series.ewm(span=20, adjust=False).mean()
        frame["EMA50"] = close_series.ewm(span=50, adjust=False).mean()
        frame["EMA200"] = close_series.ewm(span=200, adjust=False).mean()
        frame["RSI14"] = _rsi(close_series, 14)

        ema12 = close_series.ewm(span=12, adjust=False).mean()
        ema26 = close_series.ewm(span=26, adjust=False).mean()
        frame["MACD"] = ema12 - ema26
        frame["MACD_SIGNAL"] = frame["MACD"].ewm(span=9, adjust=False).mean()
        frame["ATR14"] = _atr(frame, 14)
        frame["VOL20"] = frame["Volume"].rolling(20).mean()

        last = frame.iloc[-1]
        close = float(last["Close"])
        ema20 = float(last["EMA20"])
        ema50 = float(last["EMA50"])
        ema200 = float(last["EMA200"])
        rsi = float(last["RSI14"]) if pd.notna(last["RSI14"]) else 50.0
        macd = float(last["MACD"])
        macd_signal = float(last["MACD_SIGNAL"])
        atr = float(last["ATR14"]) if pd.notna(last["ATR14"]) else 0.0

        average_volume = float(last["VOL20"]) if pd.notna(last["VOL20"]) else 0.0
        current_volume = float(last["Volume"]) if pd.notna(last["Volume"]) else 0.0
        volume_ratio = current_volume / average_volume if average_volume > 0 else 0.0

        support, resistance = _support_resistance(frame)
        distance_support = ((close / support) - 1) * 100 if support > 0 else 0.0
        upside_resistance = ((resistance / close) - 1) * 100 if close > 0 else 0.0

        if close > ema20 > ema50 > ema200:
            trend = "WZROSTOWY"
        elif close < ema20 < ema50 < ema200:
            trend = "SPADKOWY"
        else:
            trend = "MIESZANY"

        score, scan_signal = _technical_score(
            close,
            ema20,
            ema50,
            ema200,
            rsi,
            macd,
            macd_signal,
            volume_ratio,
            distance_support,
        )

        result = {
            **item,
            "scan_time": now,
            "price": close,
            "ema20": ema20,
            "ema50": ema50,
            "ema200": ema200,
            "rsi": rsi,
            "macd": macd,
            "macd_signal": macd_signal,
            "atr": atr,
            "volume_ratio": volume_ratio,
            "support": support,
            "resistance": resistance,
            "distance_support_pct": distance_support,
            "upside_resistance_pct": upside_resistance,
            "trend": trend,
            "score": score,
            "scan_signal": scan_signal,
        }
        results.append(result)

        connection.execute(
            """
            INSERT INTO scanner_results(
                ticker,name,market,currency,provider_ticker,scan_time,
                price,ema20,ema50,ema200,rsi,macd,macd_signal,atr,
                volume_ratio,support,resistance,distance_support_pct,
                upside_resistance_pct,trend,score,scan_signal
            ) VALUES(
                :ticker,:name,:market,:currency,:provider_ticker,:scan_time,
                :price,:ema20,:ema50,:ema200,:rsi,:macd,:macd_signal,:atr,
                :volume_ratio,:support,:resistance,:distance_support_pct,
                :upside_resistance_pct,:trend,:score,:scan_signal
            )
            ON CONFLICT(market, ticker) DO UPDATE SET
                name=excluded.name,
                market=excluded.market,
                currency=excluded.currency,
                provider_ticker=excluded.provider_ticker,
                scan_time=excluded.scan_time,
                price=excluded.price,
                ema20=excluded.ema20,
                ema50=excluded.ema50,
                ema200=excluded.ema200,
                rsi=excluded.rsi,
                macd=excluded.macd,
                macd_signal=excluded.macd_signal,
                atr=excluded.atr,
                volume_ratio=excluded.volume_ratio,
                support=excluded.support,
                resistance=excluded.resistance,
                distance_support_pct=excluded.distance_support_pct,
                upside_resistance_pct=excluded.upside_resistance_pct,
                trend=excluded.trend,
                score=excluded.score,
                scan_signal=excluded.scan_signal
            """,
            result,
        )

    run_cursor = connection.execute(
        """
        INSERT INTO scanner_runs(
            scan_time,period,instrument_count,success_count,failed_count
        ) VALUES(?,?,?,?,?)
        """,
        (now, period, len(universe), len(results), len(failed)),
    )
    if user_id is not None:
        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='scanner_run_owners' LIMIT 1"
        ).fetchone()
        if owner_table is not None:
            connection.execute(
                "INSERT OR IGNORE INTO scanner_run_owners(scanner_run_id,user_id) VALUES(?,?)",
                (int(run_cursor.lastrowid), int(user_id)),
            )
    connection.commit()

    results.sort(key=lambda row: row["score"], reverse=True)
    return {
        "results": results,
        "failed": failed,
        "total": len(universe),
        "success": len(results),
        "scan_time": now,
        "profile": profile,
    }


def load_results(
    connection: sqlite3.Connection,
    market: str = "WSZYSTKIE",
    minimum_score: float = 0,
    signal_filter: str = "WSZYSTKIE",
    search: str = "",
) -> list[sqlite3.Row]:
    sql = "SELECT * FROM scanner_results WHERE score >= ?"
    params: list[Any] = [minimum_score]

    if market != "WSZYSTKIE":
        sql += " AND market=?"
        params.append(market)

    if signal_filter != "WSZYSTKIE":
        sql += " AND scan_signal=?"
        params.append(signal_filter)

    if search:
        sql += " AND (ticker LIKE ? OR name LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term])

    sql += " ORDER BY score DESC, ticker"
    return connection.execute(sql, params).fetchall()


def export_results_csv(
    rows: list[sqlite3.Row],
    destination: Path,
) -> None:
    headers = [
        "ticker",
        "name",
        "market",
        "currency",
        "price",
        "score",
        "scan_signal",
        "trend",
        "rsi",
        "ema20",
        "ema50",
        "ema200",
        "macd",
        "atr",
        "volume_ratio",
        "support",
        "resistance",
        "distance_support_pct",
        "upside_resistance_pct",
        "scan_time",
    ]

    with destination.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=headers, delimiter=";")
        writer.writeheader()
        for row in rows:
            writer.writerow({header: row[header] for header in headers})
