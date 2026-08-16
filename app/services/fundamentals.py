from __future__ import annotations

from datetime import datetime
import math
import sqlite3
from typing import Any

import yfinance as yf


def _number(value: Any) -> float | None:
    try:
        if value is None:
            return None
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            return None
        return number
    except (TypeError, ValueError):
        return None


def _percent(value: Any) -> float | None:
    number = _number(value)
    if number is None:
        return None
    # Yahoo frequently returns ratios as decimal fractions.
    if abs(number) <= 3:
        return number * 100.0
    return number


def _dividend_percent(value: Any) -> float | None:
    """Normalizuje Yahoo dividendYield do wartości procentowej."""
    number = _number(value)
    if number is None:
        return None
    if abs(number) < 0.1:
        return number * 100.0
    return number


def _growth_score(value: float | None) -> float:
    if value is None:
        return 5
    if value >= 25:
        return 15
    if value >= 15:
        return 13
    if value >= 8:
        return 10
    if value >= 0:
        return 7
    if value >= -10:
        return 3
    return 0


def _roe_score(value: float | None) -> float:
    if value is None:
        return 5
    if value >= 25:
        return 15
    if value >= 18:
        return 13
    if value >= 12:
        return 10
    if value >= 7:
        return 7
    if value >= 0:
        return 3
    return 0


def _margin_score(value: float | None) -> float:
    if value is None:
        return 5
    if value >= 20:
        return 12
    if value >= 12:
        return 10
    if value >= 7:
        return 7
    if value >= 2:
        return 4
    if value >= 0:
        return 2
    return 0


def _debt_score(value: float | None) -> float:
    if value is None:
        return 5
    if value <= 30:
        return 12
    if value <= 60:
        return 10
    if value <= 100:
        return 7
    if value <= 160:
        return 3
    return 0


def _pe_score(value: float | None) -> float:
    if value is None or value <= 0:
        return 4
    if value <= 10:
        return 10
    if value <= 18:
        return 9
    if value <= 25:
        return 7
    if value <= 35:
        return 4
    return 1


def _ev_score(value: float | None) -> float:
    if value is None or value <= 0:
        return 3
    if value <= 6:
        return 8
    if value <= 10:
        return 7
    if value <= 14:
        return 5
    if value <= 20:
        return 3
    return 1


def _dividend_score(value: float | None) -> float:
    if value is None or value <= 0:
        return 2
    if value >= 6:
        return 6
    if value >= 3:
        return 5
    if value >= 1:
        return 4
    return 3


def calculate_fundamental_score(data: dict[str, Any]) -> tuple[int, str]:
    score = 0.0
    score += _growth_score(data.get("revenue_growth"))
    score += _growth_score(data.get("earnings_growth"))
    score += _roe_score(data.get("roe"))
    score += _margin_score(data.get("net_margin"))
    score += _debt_score(data.get("debt_to_equity"))
    score += _pe_score(data.get("pe"))
    score += _ev_score(data.get("ev_ebitda"))
    score += _dividend_score(data.get("dividend_yield"))

    # Cash-flow and liquidity quality.
    current_ratio = data.get("current_ratio")
    if current_ratio is None:
        score += 3
    elif current_ratio >= 1.5:
        score += 6
    elif current_ratio >= 1:
        score += 4
    elif current_ratio >= 0.7:
        score += 2

    free_cash_flow = data.get("free_cash_flow")
    if free_cash_flow is None:
        score += 3
    elif free_cash_flow > 0:
        score += 6

    score = max(0, min(100, round(score)))

    if score >= 85:
        rating = "BARDZO MOCNE"
    elif score >= 72:
        rating = "MOCNE"
    elif score >= 58:
        rating = "DOBRE / NEUTRALNE"
    elif score >= 42:
        rating = "SŁABE"
    else:
        rating = "BARDZO SŁABE"

    return score, rating


def provider_symbol(
    ticker: str,
    market: str,
    provider_ticker: str = "",
) -> str:
    """Return a Yahoo-compatible symbol without changing Inwestor's logical ticker."""
    ticker = str(ticker or "").strip().upper()
    market = str(market or "").strip().upper()
    override = str(provider_ticker or "").strip().upper()

    def _usa_symbol(value: str) -> str:
        symbol = value[:-3] if value.endswith(".US") else value
        symbol = symbol.rstrip(".")
        aliases = {
            "GOOGC": "GOOG",
            "BRK.B": "BRK-B",
            "BF.B": "BF-B",
        }
        return aliases.get(symbol, symbol)

    if market == "USA":
        return _usa_symbol(override or ticker)

    if override:
        if market == "GPW" and override.endswith(".PL"):
            base = override[:-3].rstrip(".")
            return f"{base}.WA" if base else ticker
        return override

    if market == "GPW":
        return f"{ticker}.WA" if "." not in ticker else ticker
    if market == "XETRA":
        return f"{ticker}.DE" if "." not in ticker else ticker
    return ticker


def fetch_fundamentals(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(symbol)
    info = ticker.info or {}

    data = {
        "pe": _number(info.get("trailingPE") or info.get("forwardPE")),
        "pb": _number(info.get("priceToBook")),
        "ev_ebitda": _number(info.get("enterpriseToEbitda")),
        "roe": _percent(info.get("returnOnEquity")),
        "roa": _percent(info.get("returnOnAssets")),
        "gross_margin": _percent(info.get("grossMargins")),
        "operating_margin": _percent(info.get("operatingMargins")),
        "net_margin": _percent(info.get("profitMargins")),
        "revenue_growth": _percent(info.get("revenueGrowth")),
        "earnings_growth": _percent(info.get("earningsGrowth")),
        "debt_to_equity": _number(info.get("debtToEquity")),
        "current_ratio": _number(info.get("currentRatio")),
        "dividend_yield": _dividend_percent(
            info.get("dividendYield")
        ),
        "payout_ratio": _percent(info.get("payoutRatio")),
        "market_cap": _number(info.get("marketCap")),
        "enterprise_value": _number(info.get("enterpriseValue")),
        "free_cash_flow": _number(info.get("freeCashflow")),
        "operating_cash_flow": _number(info.get("operatingCashflow")),
        "total_revenue": _number(info.get("totalRevenue")),
        "net_income": _number(info.get("netIncomeToCommon")),
        "beta": _number(info.get("beta")),
        "sector": str(info.get("sector") or ""),
        "industry": str(info.get("industry") or ""),
        "currency": str(info.get("currency") or ""),
        "source": "Yahoo Finance / yfinance",
    }
    score, rating = calculate_fundamental_score(data)
    data["fundamental_score"] = score
    data["fundamental_rating"] = rating
    return data


def save_fundamentals(
    connection: sqlite3.Connection,
    ticker: str,
    name: str,
    market: str,
    currency: str,
    provider_ticker: str,
    data: dict[str, Any],
) -> None:
    """Zapisz lub zaktualizuj dane fundamentalne.

    Celowo nie używamy ``ON CONFLICT(market,ticker)``. Starsze bazy oraz lekkie
    schematy testowe mogą nie mieć unikalnego indeksu na kolumnie ``ticker``.
    Sekwencja UPDATE -> INSERT zachowuje kompatybilność z każdym wspieranym
    wariantem schematu, a jednocześnie nie duplikuje istniejącego rekordu.
    """
    payload = {
        "ticker": ticker,
        "name": name,
        "market": market,
        "currency": currency or data.get("currency", ""),
        "provider_ticker": provider_ticker,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        **data,
    }

    # Dostawcy mogą zwracać częściowe dane. Każdy parametr używany przez
    # zapytania SQL musi jednak istnieć w mapie bindowania. Braki zapisujemy
    # jako NULL (lub pusty tekst dla pól opisowych), aby warstwa jakości mogła
    # oznaczyć rekord jako PARTIAL/INSUFFICIENT zamiast przerywać aktualizację.
    numeric_fields = (
        "pe", "pb", "ev_ebitda", "roe", "roa", "gross_margin",
        "operating_margin", "net_margin", "revenue_growth",
        "earnings_growth", "debt_to_equity", "current_ratio",
        "dividend_yield", "payout_ratio", "market_cap",
        "enterprise_value", "free_cash_flow", "operating_cash_flow",
        "total_revenue", "net_income", "beta", "fundamental_score",
    )
    text_fields = ("sector", "industry", "fundamental_rating", "source")
    for field in numeric_fields:
        payload.setdefault(field, None)
    for field in text_fields:
        payload.setdefault(field, "")

    assignments = """
        name=:name,
        market=:market,
        currency=:currency,
        provider_ticker=:provider_ticker,
        updated_at=:updated_at,
        pe=:pe,
        pb=:pb,
        ev_ebitda=:ev_ebitda,
        roe=:roe,
        roa=:roa,
        gross_margin=:gross_margin,
        operating_margin=:operating_margin,
        net_margin=:net_margin,
        revenue_growth=:revenue_growth,
        earnings_growth=:earnings_growth,
        debt_to_equity=:debt_to_equity,
        current_ratio=:current_ratio,
        dividend_yield=:dividend_yield,
        payout_ratio=:payout_ratio,
        market_cap=:market_cap,
        enterprise_value=:enterprise_value,
        free_cash_flow=:free_cash_flow,
        operating_cash_flow=:operating_cash_flow,
        total_revenue=:total_revenue,
        net_income=:net_income,
        beta=:beta,
        sector=:sector,
        industry=:industry,
        fundamental_score=:fundamental_score,
        fundamental_rating=:fundamental_rating,
        source=:source
    """

    cursor = connection.execute(
        f"UPDATE fundamentals SET {assignments} WHERE market=:market AND ticker=:ticker",
        payload,
    )
    if cursor.rowcount == 0:
        connection.execute(
            """
            INSERT INTO fundamentals(
                ticker,name,market,currency,provider_ticker,updated_at,
                pe,pb,ev_ebitda,roe,roa,gross_margin,operating_margin,
                net_margin,revenue_growth,earnings_growth,debt_to_equity,
                current_ratio,dividend_yield,payout_ratio,market_cap,
                enterprise_value,free_cash_flow,operating_cash_flow,
                total_revenue,net_income,beta,sector,industry,
                fundamental_score,fundamental_rating,source
            ) VALUES(
                :ticker,:name,:market,:currency,:provider_ticker,:updated_at,
                :pe,:pb,:ev_ebitda,:roe,:roa,:gross_margin,:operating_margin,
                :net_margin,:revenue_growth,:earnings_growth,:debt_to_equity,
                :current_ratio,:dividend_yield,:payout_ratio,:market_cap,
                :enterprise_value,:free_cash_flow,:operating_cash_flow,
                :total_revenue,:net_income,:beta,:sector,:industry,
                :fundamental_score,:fundamental_rating,:source
            )
            """,
            payload,
        )
    connection.commit()


def refresh_all_fundamentals(
    connection: sqlite3.Connection,
) -> dict[str, Any]:
    instruments: dict[str, dict[str, str]] = {}

    for row in connection.execute(
        """
        SELECT ticker,name,market,currency,ticker_full
        FROM instruments
        """
    ):
        instruments[row["ticker"]] = {
            "ticker": row["ticker"],
            "name": row["name"],
            "market": row["market"],
            "currency": row["currency"],
            "provider_ticker": "",
        }

    for row in connection.execute(
        """
        SELECT ticker,name,market,currency,provider_ticker
        FROM scanner_results
        """
    ):
        instruments.setdefault(
            row["ticker"],
            {
                "ticker": row["ticker"],
                "name": row["name"],
                "market": row["market"],
                "currency": row["currency"],
                "provider_ticker": row["provider_ticker"],
            },
        )

    updated = 0
    failed: list[str] = []

    for item in instruments.values():
        symbol = provider_symbol(
            item["ticker"],
            item["market"],
            item["provider_ticker"],
        )
        try:
            data = fetch_fundamentals(symbol)
            save_fundamentals(
                connection,
                ticker=item["ticker"],
                name=item["name"],
                market=item["market"],
                currency=item["currency"],
                provider_ticker=symbol,
                data=data,
            )
            updated += 1
        except Exception as exc:
            failed.append(f"{item['ticker']} → {symbol}: {exc}")

    return {
        "updated": updated,
        "failed": failed,
        "total": len(instruments),
    }


def update_combined_scores(connection: sqlite3.Connection) -> None:
    rows = connection.execute(
        """
        SELECT
            s.ticker,
            s.name,
            s.market,
            s.score AS technical_score,
            f.fundamental_score,
            f.fundamental_rating,
            s.scan_signal,
            s.trend,
            s.price,
            s.rsi,
            f.pe,
            f.ev_ebitda,
            f.roe,
            f.revenue_growth,
            f.earnings_growth,
            f.dividend_yield
        FROM scanner_results s
        LEFT JOIN fundamentals f ON f.ticker=s.ticker
        """
    ).fetchall()

    now = datetime.now().isoformat(timespec="seconds")

    for row in rows:
        technical = float(row["technical_score"] or 0)
        fundamental = (
            float(row["fundamental_score"])
            if row["fundamental_score"] is not None
            else 50.0
        )

        combined = round(technical * 0.40 + fundamental * 0.60)
        if combined >= 85:
            rating = "TOP KANDYDAT"
        elif combined >= 72:
            rating = "ATRAKCYJNY"
        elif combined >= 58:
            rating = "OBSERWUJ"
        elif combined >= 42:
            rating = "NEUTRALNY"
        else:
            rating = "SŁABY"

        connection.execute(
            """
            INSERT INTO combined_scores(
                ticker,name,market,updated_at,technical_score,
                fundamental_score,combined_score,combined_rating
            ) VALUES(?,?,?,?,?,?,?,?)
            ON CONFLICT(ticker) DO UPDATE SET
                name=excluded.name,
                market=excluded.market,
                updated_at=excluded.updated_at,
                technical_score=excluded.technical_score,
                fundamental_score=excluded.fundamental_score,
                combined_score=excluded.combined_score,
                combined_rating=excluded.combined_rating
            """,
            (
                row["ticker"],
                row["name"],
                row["market"],
                now,
                technical,
                fundamental,
                combined,
                rating,
            ),
        )

    connection.commit()
