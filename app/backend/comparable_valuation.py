from __future__ import annotations

import math
import sqlite3
from typing import Any


MODEL_WEIGHTS = {
    "PE": 30,
    "EV_EBITDA": 30,
    "PB": 20,
    "PS": 20,
}


def _number(value: Any) -> float | None:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (name,),
    ).fetchone()
    return row is not None


def _row_dict(cursor: sqlite3.Cursor, row: sqlite3.Row | tuple) -> dict[str, Any]:
    if isinstance(row, sqlite3.Row):
        return dict(row)
    return dict(zip((item[0] for item in cursor.description), row))


def _latest_fundamental(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str, Any]:
    if not _table_exists(connection, "fundamentals"):
        raise ValueError("Brak tabeli fundamentals.")
    cursor = connection.execute(
        """
        SELECT *
        FROM fundamentals
        WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
        ORDER BY updated_at DESC
        LIMIT 1
        """,
        (market, ticker),
    )
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Brak danych fundamentalnych dla {market}:{ticker}.")
    return _row_dict(cursor, row)


def _latest_statement(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str, Any] | None:
    if not _table_exists(connection, "financial_statements"):
        return None
    cursor = connection.execute(
        """
        SELECT *
        FROM financial_statements
        WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
          AND period_type='ANNUAL'
        ORDER BY period_end DESC
        LIMIT 1
        """,
        (market, ticker),
    )
    row = cursor.fetchone()
    return _row_dict(cursor, row) if row is not None else None


def _latest_price(connection: sqlite3.Connection, ticker: str) -> float | None:
    if not _table_exists(connection, "quotes"):
        return None
    row = connection.execute(
        "SELECT price FROM quotes WHERE UPPER(ticker)=UPPER(?) LIMIT 1",
        (ticker,),
    ).fetchone()
    return _number(row[0]) if row else None



def _industry(connection: sqlite3.Connection, market: str, ticker: str) -> str:
    if _table_exists(connection, "fundamentals"):
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(fundamentals)")
        }
        if "industry" in columns:
            row = connection.execute(
                "SELECT COALESCE(industry,'') FROM fundamentals "
                "WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) "
                "ORDER BY updated_at DESC LIMIT 1",
                (market, ticker),
            ).fetchone()
            if row and str(row[0] or "").strip():
                return str(row[0]).strip()
    return ""


def _sector(connection: sqlite3.Connection, market: str, ticker: str) -> str:
    if _table_exists(connection,'fundamentals'):
        columns={row[1] for row in connection.execute('PRAGMA table_info(fundamentals)')}
        if 'sector' in columns:
            row=connection.execute("SELECT COALESCE(sector,'') FROM fundamentals WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) ORDER BY updated_at DESC LIMIT 1",(market,ticker)).fetchone()
            if row and str(row[0] or '').strip(): return str(row[0]).strip()
    if not _table_exists(connection,'watchlist'): return ''
    columns={row[1] for row in connection.execute('PRAGMA table_info(watchlist)')}
    if 'sector' not in columns: return ''
    row=connection.execute("SELECT COALESCE(sector,'') FROM watchlist WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) LIMIT 1",(market,ticker)).fetchone()
    return str(row[0] or '').strip() if row else ''

def _all_fundamentals(connection: sqlite3.Connection, market: str) -> list[dict[str, Any]]:
    cursor = connection.execute(
        """
        SELECT *
        FROM fundamentals
        WHERE UPPER(market)=UPPER(?) AND COALESCE(ticker,'')<>''
        ORDER BY UPPER(ticker), updated_at DESC
        """,
        (market,),
    )
    columns = [item[0] for item in cursor.description]
    seen: set[str] = set()
    items: list[dict[str, Any]] = []
    for row in cursor.fetchall():
        item = dict(row) if isinstance(row, sqlite3.Row) else dict(zip(columns, row))
        ticker = str(item.get("ticker") or "").upper()
        if ticker in seen:
            continue
        seen.add(ticker)
        items.append(item)
    return items



def _peer_industry_map(
    connection: sqlite3.Connection,
    market: str,
) -> dict[str, str]:
    result = {}
    if _table_exists(connection, "fundamentals"):
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(fundamentals)")
        }
        if "industry" in columns:
            rows = connection.execute(
                "SELECT ticker,COALESCE(industry,'') FROM fundamentals "
                "WHERE UPPER(market)=UPPER(?) ORDER BY updated_at DESC",
                (market,),
            ).fetchall()
            for row in rows:
                ticker = str(row[0] or "").upper()
                industry = str(row[1] or "").strip()
                if ticker and ticker not in result and industry:
                    result[ticker] = industry
    return result


def _peer_sector_map(connection: sqlite3.Connection, market: str) -> dict[str, str]:
    result={}
    if _table_exists(connection,'fundamentals'):
        columns={row[1] for row in connection.execute('PRAGMA table_info(fundamentals)')}
        if 'sector' in columns:
            for row in connection.execute("SELECT ticker,COALESCE(sector,'') FROM fundamentals WHERE UPPER(market)=UPPER(?) ORDER BY updated_at DESC",(market,)).fetchall():
                ticker=str(row[0] or '').upper(); sector=str(row[1] or '').strip()
                if ticker and ticker not in result and sector: result[ticker]=sector
    if _table_exists(connection,'watchlist'):
        columns={row[1] for row in connection.execute('PRAGMA table_info(watchlist)')}
        if 'sector' in columns:
            for row in connection.execute("SELECT ticker,COALESCE(sector,'') FROM watchlist WHERE UPPER(market)=UPPER(?)",(market,)).fetchall():
                ticker=str(row[0] or '').upper(); sector=str(row[1] or '').strip()
                if ticker and ticker not in result and sector: result[ticker]=sector
    return result

def _peer_ps(connection: sqlite3.Connection, peer: dict[str, Any]) -> float | None:
    market_cap = _number(peer.get("market_cap"))
    if market_cap is None or market_cap <= 0:
        return None
    statement = _latest_statement(
        connection,
        str(peer.get("market") or ""),
        str(peer.get("ticker") or ""),
    )
    revenue = _number((statement or {}).get("revenue"))
    if revenue is None or revenue <= 0:
        return None
    return market_cap / revenue


def _percentile(values: list[float], fraction: float) -> float:
    if not values:
        raise ValueError("empty values")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _peer_multiple(peer: dict[str, Any], model: str, connection: sqlite3.Connection) -> float | None:
    if model == "PE":
        value = _number(peer.get("pe"))
    elif model == "PB":
        value = _number(peer.get("pb"))
    elif model == "EV_EBITDA":
        value = _number(peer.get("ev_ebitda"))
    elif model == "PS":
        value = _peer_ps(connection, peer)
    else:
        value = None
    return value if value is not None and value > 0 else None


def _target_inputs(
    connection: sqlite3.Connection,
    fundamental: dict[str, Any],
    statement: dict[str, Any] | None,
    price: float,
) -> dict[str, Any]:
    market_cap = _number(fundamental.get("market_cap"))
    shares = _number(fundamental.get("shares_outstanding"))
    if (shares is None or shares <= 0) and market_cap and market_cap > 0:
        shares = market_cap / price

    total_debt = _number((statement or {}).get("total_debt")) or 0.0
    cash = _number((statement or {}).get("cash_and_cash_equivalents")) or 0.0
    net_debt = total_debt - cash

    revenue = _number((statement or {}).get("revenue"))
    ebitda = _number((statement or {}).get("ebitda"))
    eps = _number((statement or {}).get("eps"))

    pe = _number(fundamental.get("pe"))
    pb = _number(fundamental.get("pb"))
    ev_ebitda = _number(fundamental.get("ev_ebitda"))
    ps = (market_cap / revenue) if market_cap and revenue and revenue > 0 else None

    eps_per_share = eps if eps is not None and eps > 0 else (price / pe if pe and pe > 0 else None)
    book_value_per_share = price / pb if pb and pb > 0 else None
    sales_per_share = revenue / shares if revenue and shares and shares > 0 else (price / ps if ps and ps > 0 else None)

    return {
        "shares": shares,
        "market_cap": market_cap,
        "net_debt": net_debt,
        "revenue": revenue,
        "ebitda": ebitda,
        "eps_per_share": eps_per_share,
        "book_value_per_share": book_value_per_share,
        "sales_per_share": sales_per_share,
        "current_multiples": {
            "PE": pe,
            "PB": pb,
            "EV_EBITDA": ev_ebitda,
            "PS": ps,
        },
    }


def _fair_value_for_multiple(
    model: str,
    multiple: float,
    inputs: dict[str, Any],
) -> float | None:
    if multiple <= 0:
        return None
    if model == "PE":
        base = _number(inputs.get("eps_per_share"))
        return base * multiple if base and base > 0 else None
    if model == "PB":
        base = _number(inputs.get("book_value_per_share"))
        return base * multiple if base and base > 0 else None
    if model == "PS":
        base = _number(inputs.get("sales_per_share"))
        return base * multiple if base and base > 0 else None
    if model == "EV_EBITDA":
        ebitda = _number(inputs.get("ebitda"))
        shares = _number(inputs.get("shares"))
        net_debt = _number(inputs.get("net_debt")) or 0.0
        if ebitda is None or ebitda <= 0 or shares is None or shares <= 0:
            return None
        enterprise_value = ebitda * multiple
        equity_value = enterprise_value - net_debt
        return equity_value / shares if equity_value > 0 else None
    return None


def _confidence(peer_count: int, peer_source: str) -> int:
    if peer_count < 3:
        return 0
    if peer_count >= 20:
        base = 90
    elif peer_count >= 10:
        base = 82
    elif peer_count >= 5:
        base = 70
    else:
        base = 58

    source = str(peer_source or "").upper()
    bonus = 8 if source == "INDUSTRY" else 5 if source == "SECTOR" else 0
    return min(95, base + bonus)


def comparable_valuation(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")

    fundamental = _latest_fundamental(connection, market, ticker)
    statement = _latest_statement(connection, market, ticker)
    price = _latest_price(connection, ticker)
    if price is None or price <= 0:
        raise ValueError(f"Brak aktualnego kursu dla {market}:{ticker}.")

    sector = _sector(connection, market, ticker)
    industry = _industry(connection, market, ticker)
    sector_map = _peer_sector_map(connection, market)
    industry_map = _peer_industry_map(connection, market)

    all_peers = [
        item for item in _all_fundamentals(connection, market)
        if str(item.get("ticker") or "").upper() != ticker
    ]

    industry_peers = []
    if industry:
        industry_peers = [
            item for item in all_peers
            if industry_map.get(
                str(item.get("ticker") or "").upper(), ""
            ) == industry
        ]

    sector_peers = []
    if sector:
        sector_peers = [
            item for item in all_peers
            if sector_map.get(
                str(item.get("ticker") or "").upper(), ""
            ) == sector
        ]

    # Require at least 3 peers.
    # Priority: same industry -> same sector -> whole market.
    if len(industry_peers) >= 3:
        peers = industry_peers
        peer_source = "INDUSTRY"
    elif len(sector_peers) >= 3:
        peers = sector_peers
        peer_source = "SECTOR"
    else:
        peers = all_peers
        peer_source = "MARKET"

    warnings: list[str] = []
    if peer_source == "SECTOR" and industry:
        warnings.append(
            f"Za mało porównywalnych spółek w branży '{industry}'; "
            f"użyto sektora '{sector or 'UNKNOWN'}'."
        )
    elif peer_source == "MARKET":
        if industry:
            warnings.append(
                f"Za mało porównywalnych spółek w branży '{industry}' "
                f"i sektorze '{sector or 'UNKNOWN'}'; użyto median rynku {market}."
            )
        elif sector:
            warnings.append(
                f"Za mało porównywalnych spółek w sektorze '{sector}'; "
                f"użyto median rynku {market}."
            )
        else:
            warnings.append(
                f"Brak branży i sektora dla {market}:{ticker}; "
                f"użyto median rynku {market}."
            )

    inputs = _target_inputs(connection, fundamental, statement, price)
    models: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    for model, label in (
        ("PE", "P/E"),
        ("EV_EBITDA", "EV/EBITDA"),
        ("PB", "P/BV"),
        ("PS", "P/S"),
    ):
        values = [
            value for peer in peers
            if (value := _peer_multiple(peer, model, connection)) is not None
        ]
        if len(values) < 3:
            skipped.append({
                "model": model,
                "reason": f"Za mało wiarygodnych danych peerów ({len(values)}/3).",
            })
            continue

        p25 = _percentile(values, 0.25)
        median = _percentile(values, 0.50)
        p75 = _percentile(values, 0.75)
        bear = _fair_value_for_multiple(model, p25, inputs)
        base = _fair_value_for_multiple(model, median, inputs)
        bull = _fair_value_for_multiple(model, p75, inputs)
        if bear is None or base is None or bull is None or base <= 0:
            skipped.append({
                "model": model,
                "reason": "Brak danych spółki potrzebnych do przełożenia mnożnika na wartość akcji.",
            })
            continue

        models.append({
            "model": model,
            "label": label,
            "weight": MODEL_WEIGHTS[model],
            "peer_source": peer_source,
            "peer_count": len(values),
            "current_multiple": inputs["current_multiples"].get(model),
            "target_p25": p25,
            "target_median": median,
            "target_p75": p75,
            "bear_value": bear,
            "base_value": base,
            "bull_value": bull,
            "confidence_score": _confidence(len(values), peer_source),
        })

    if not models:
        raise ValueError("Brak co najmniej jednej wiarygodnej metody porównawczej.")

    total_weight = sum(item["weight"] for item in models)
    bear_value = sum(item["bear_value"] * item["weight"] for item in models) / total_weight
    base_value = sum(item["base_value"] * item["weight"] for item in models) / total_weight
    bull_value = sum(item["bull_value"] * item["weight"] for item in models) / total_weight

    weighted_confidence = (
        sum(item["confidence_score"] * item["weight"] for item in models) / total_weight
    )
    model_spread = (bull_value - bear_value) / base_value if base_value > 0 else 1.0
    confidence_score = int(
        max(20, min(95, round(weighted_confidence - min(20.0, model_spread * 20.0))))
    )

    upside_pct = (base_value / price - 1.0) * 100.0
    return {
        "market": market,
        "ticker": ticker,
        "currency": str(fundamental.get("currency") or (statement or {}).get("currency") or ""),
        "sector": sector,
        "peer_source": peer_source,
        "peer_universe_count": len(peers),
        "current_price": price,
        "bear_value": bear_value,
        "base_value": base_value,
        "bull_value": bull_value,
        "upside_pct": upside_pct,
        "confidence_score": confidence_score,
        "models": models,
        "skipped": skipped,
        "warnings": warnings,
    }
