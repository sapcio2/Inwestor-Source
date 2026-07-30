from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
import json
import math
import sqlite3
from typing import Any

from app.core.services import fair_value_source
from app.decision.helpers import fetch_one, safe_float


@dataclass
class ValuationMethodResult:
    method: str
    fair_value: float
    weight: float
    available: bool
    confidence: int
    assumptions: list[str]
    warnings: list[str]


@dataclass
class CompanyValuation:
    ticker: str
    name: str
    current_price: float
    currency: str
    conservative_value: float
    base_value: float
    optimistic_value: float
    fair_value: float
    margin_of_safety_pct: float
    upside_pct: float
    confidence: int
    rating: str
    methods: list[ValuationMethodResult]
    warnings: list[str]
    created_at: str


DEFAULT_METHOD_WEIGHTS = {
    "pe": 0.25,
    "ev_ebitda": 0.20,
    "pb": 0.10,
    "dividend": 0.10,
    "growth": 0.15,
    "dcf_proxy": 0.20,
}

def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))

def _sector_target_pe(sector: str) -> float:
    sector = (sector or "").lower()
    mapping = {
        "bank": 10.0,
        "ubez": 12.0,
        "dewel": 9.0,
        "handel": 18.0,
        "retail": 18.0,
        "technolog": 24.0,
        "software": 24.0,
        "przemysł": 13.0,
        "lotnic": 12.0,
        "transport": 12.0,
        "energet": 9.0,
        "telekom": 11.0,
        "spożyw": 14.0,
        "media": 14.0,
        "finans": 11.0,
    }
    for key, value in mapping.items():
        if key in sector:
            return value
    return 15.0


def _sector_target_ev_ebitda(sector: str) -> float:
    sector = (sector or "").lower()
    mapping = {
        "bank": 0.0,
        "ubez": 0.0,
        "dewel": 7.0,
        "handel": 10.0,
        "retail": 10.0,
        "technolog": 15.0,
        "software": 15.0,
        "przemysł": 8.0,
        "lotnic": 7.5,
        "transport": 7.5,
        "energet": 6.0,
        "telekom": 7.0,
        "spożyw": 8.0,
        "media": 8.0,
    }
    for key, value in mapping.items():
        if key in sector:
            return value
    return 9.0


def _sector_target_pb(sector: str) -> float:
    sector = (sector or "").lower()
    if "bank" in sector:
        return 1.4
    if "ubez" in sector:
        return 1.8
    if "dewel" in sector:
        return 1.2
    if "technolog" in sector or "software" in sector:
        return 4.0
    return 2.0


def _method_result(
    method: str,
    fair_value: float,
    weight: float,
    available: bool,
    confidence: int,
    assumptions: list[str],
    warnings: list[str],
) -> ValuationMethodResult:
    return ValuationMethodResult(
        method=method,
        fair_value=max(0.0, fair_value),
        weight=weight,
        available=available,
        confidence=max(0, min(100, confidence)),
        assumptions=assumptions,
        warnings=warnings,
    )


def _pe_valuation(current_price: float, pe: float, target_pe: float) -> ValuationMethodResult:
    if current_price <= 0 or pe <= 0:
        return _method_result(
            "C/Z",
            0,
            DEFAULT_METHOD_WEIGHTS["pe"],
            False,
            0,
            [],
            ["brak dodatniego C/Z lub kursu"],
        )
    eps = current_price / pe
    fair = eps * target_pe
    return _method_result(
        "C/Z",
        fair,
        DEFAULT_METHOD_WEIGHTS["pe"],
        True,
        75,
        [f"docelowe C/Z: {target_pe:.1f}", f"bieżące C/Z: {pe:.1f}"],
        [],
    )


def _ev_ebitda_valuation(
    current_price: float,
    ev_ebitda: float,
    target_ev: float,
) -> ValuationMethodResult:
    if current_price <= 0 or ev_ebitda <= 0 or target_ev <= 0:
        return _method_result(
            "EV/EBITDA",
            0,
            DEFAULT_METHOD_WEIGHTS["ev_ebitda"],
            False,
            0,
            [],
            ["brak poprawnego EV/EBITDA"],
        )
    fair = current_price * target_ev / ev_ebitda
    return _method_result(
        "EV/EBITDA",
        fair,
        DEFAULT_METHOD_WEIGHTS["ev_ebitda"],
        True,
        70,
        [
            f"docelowe EV/EBITDA: {target_ev:.1f}",
            f"bieżące EV/EBITDA: {ev_ebitda:.1f}",
        ],
        [],
    )


def _pb_valuation(current_price: float, pb: float, target_pb: float) -> ValuationMethodResult:
    if current_price <= 0 or pb <= 0:
        return _method_result(
            "C/WK",
            0,
            DEFAULT_METHOD_WEIGHTS["pb"],
            False,
            0,
            [],
            ["brak poprawnego C/WK"],
        )
    book_per_share = current_price / pb
    fair = book_per_share * target_pb
    return _method_result(
        "C/WK",
        fair,
        DEFAULT_METHOD_WEIGHTS["pb"],
        True,
        55,
        [f"docelowe C/WK: {target_pb:.1f}", f"bieżące C/WK: {pb:.1f}"],
        [],
    )


def _dividend_valuation(
    current_price: float,
    dividend_yield: float,
    target_yield: float,
) -> ValuationMethodResult:
    if current_price <= 0 or dividend_yield <= 0 or target_yield <= 0:
        return _method_result(
            "Dywidenda",
            0,
            DEFAULT_METHOD_WEIGHTS["dividend"],
            False,
            0,
            [],
            ["brak dodatniej stopy dywidendy"],
        )
    dividend_per_share = current_price * dividend_yield / 100
    fair = dividend_per_share / (target_yield / 100)
    return _method_result(
        "Dywidenda",
        fair,
        DEFAULT_METHOD_WEIGHTS["dividend"],
        True,
        60,
        [
            f"docelowa stopa dywidendy: {target_yield:.1f}%",
            f"bieżąca stopa dywidendy: {dividend_yield:.1f}%",
        ],
        [],
    )


def _growth_valuation(
    current_price: float,
    pe: float,
    earnings_growth: float,
    roe: float,
) -> ValuationMethodResult:
    if current_price <= 0 or pe <= 0:
        return _method_result(
            "Wzrost/PEG",
            0,
            DEFAULT_METHOD_WEIGHTS["growth"],
            False,
            0,
            [],
            ["brak C/Z do modelu wzrostowego"],
        )
    growth = _clamp(earnings_growth, -20, 35)
    quality_bonus = _clamp((roe - 10) * 0.25, -3, 5)
    justified_pe = _clamp(10 + growth * 0.45 + quality_bonus, 7, 28)
    eps = current_price / pe
    fair = eps * justified_pe
    warnings = []
    if earnings_growth <= 0:
        warnings.append("brak dodatniego wzrostu zysku")
    return _method_result(
        "Wzrost/PEG",
        fair,
        DEFAULT_METHOD_WEIGHTS["growth"],
        True,
        60 if earnings_growth > 0 else 40,
        [
            f"uzasadnione C/Z: {justified_pe:.1f}",
            f"wzrost zysku: {earnings_growth:.1f}%",
            f"ROE: {roe:.1f}%",
        ],
        warnings,
    )


def _dcf_proxy_valuation(
    current_price: float,
    free_cash_flow: float,
    operating_cash_flow: float,
    market_cap: float,
    revenue_growth: float,
    earnings_growth: float,
    debt_to_equity: float,
) -> ValuationMethodResult:
    if current_price <= 0 or market_cap <= 0:
        return _method_result(
            "DCF proxy",
            0,
            DEFAULT_METHOD_WEIGHTS["dcf_proxy"],
            False,
            0,
            [],
            ["brak kapitalizacji do modelu DCF proxy"],
        )

    cash_flow = free_cash_flow if free_cash_flow > 0 else operating_cash_flow
    if cash_flow <= 0:
        return _method_result(
            "DCF proxy",
            0,
            DEFAULT_METHOD_WEIGHTS["dcf_proxy"],
            False,
            0,
            [],
            ["brak dodatnich przepływów pieniężnych"],
        )

    fcf_yield = cash_flow / market_cap
    growth = _clamp((revenue_growth + earnings_growth) / 2, -5, 20) / 100
    discount_rate = 0.105
    if debt_to_equity > 150:
        discount_rate += 0.02
    elif debt_to_equity > 80:
        discount_rate += 0.01

    terminal_growth = _clamp(growth * 0.35, 0.0, 0.035)
    normalized_yield = max(0.02, fcf_yield)
    value_multiple = (1 + growth) / max(0.03, discount_rate - terminal_growth)
    fair_to_market = normalized_yield * value_multiple
    fair = current_price * _clamp(fair_to_market, 0.35, 2.50)

    return _method_result(
        "DCF proxy",
        fair,
        DEFAULT_METHOD_WEIGHTS["dcf_proxy"],
        True,
        55,
        [
            f"FCF yield: {fcf_yield * 100:.1f}%",
            f"wzrost bazowy: {growth * 100:.1f}%",
            f"stopa dyskontowa: {discount_rate * 100:.1f}%",
        ],
        ["model uproszczony — nie zastępuje pełnego DCF"],
    )


def value_company(connection: sqlite3.Connection, ticker: str) -> CompanyValuation:
    instrument = fetch_one(
        connection,
        """
        SELECT i.ticker,i.name,i.currency,i.market,
               COALESCE(m.sector,'') AS sector
        FROM instruments i
        LEFT JOIN company_metadata m ON m.ticker=i.ticker
        WHERE i.ticker=?
        """,
        (ticker,),
    )
    if instrument is None:
        raise ValueError(f"Nie znaleziono instrumentu {ticker}.")

    quote = fetch_one(
        connection,
        "SELECT price,quote_time FROM quotes WHERE ticker=?",
        (ticker,),
    )
    fundamental = fetch_one(
        connection,
        "SELECT * FROM fundamentals WHERE ticker=?",
        (ticker,),
    )

    current_price = safe_float(quote["price"]) if quote else 0.0
    if current_price <= 0:
        raise ValueError(f"Brak aktualnego kursu dla {ticker}.")

    sector = instrument["sector"] or ""
    target_pe = _sector_target_pe(sector)
    target_ev = _sector_target_ev_ebitda(sector)
    target_pb = _sector_target_pb(sector)

    if fundamental is None:
        methods = [
            _method_result(
                "Brak danych",
                0,
                1.0,
                False,
                0,
                [],
                ["brak danych fundamentalnych"],
            )
        ]
    else:
        dividend_yield = safe_float(fundamental["dividend_yield"])
        target_yield = 4.0
        if dividend_yield > 0:
            target_yield = _clamp(dividend_yield, 2.5, 6.0)

        methods = [
            _pe_valuation(
                current_price,
                safe_float(fundamental["pe"]),
                target_pe,
            ),
            _ev_ebitda_valuation(
                current_price,
                safe_float(fundamental["ev_ebitda"]),
                target_ev,
            ),
            _pb_valuation(
                current_price,
                safe_float(fundamental["pb"]),
                target_pb,
            ),
            _dividend_valuation(
                current_price,
                dividend_yield,
                target_yield,
            ),
            _growth_valuation(
                current_price,
                safe_float(fundamental["pe"]),
                safe_float(fundamental["earnings_growth"]),
                safe_float(fundamental["roe"]),
            ),
            _dcf_proxy_valuation(
                current_price,
                safe_float(fundamental["free_cash_flow"]),
                safe_float(fundamental["operating_cash_flow"]),
                safe_float(fundamental["market_cap"]),
                safe_float(fundamental["revenue_growth"]),
                safe_float(fundamental["earnings_growth"]),
                safe_float(fundamental["debt_to_equity"]),
            ),
        ]

    available = [method for method in methods if method.available and method.fair_value > 0]
    if not available:
        fair_value = current_price
        confidence = 10
        warnings = ["brak wystarczających danych — wartość godziwa równa kursowi"]
    else:
        total_weight = sum(method.weight for method in available)
        fair_value = sum(
            method.fair_value * method.weight for method in available
        ) / total_weight
        confidence = round(
            sum(method.confidence * method.weight for method in available)
            / total_weight
        )
        warnings = []
        for method in methods:
            warnings.extend(method.warnings)
        if len(available) < 3:
            warnings.append("wycena oparta na mniej niż trzech metodach")
            confidence = min(confidence, 50)

    dispersion = 0.0
    if len(available) >= 2 and fair_value > 0:
        variance = sum(
            (method.fair_value - fair_value) ** 2 for method in available
        ) / len(available)
        dispersion = math.sqrt(variance) / fair_value
        if dispersion > 0.35:
            warnings.append("duża rozbieżność między metodami wyceny")
            confidence -= 10

    conservative = fair_value * (0.82 if confidence >= 50 else 0.75)
    optimistic = fair_value * (1.18 if confidence >= 50 else 1.25)
    margin = (fair_value - current_price) / fair_value * 100 if fair_value > 0 else 0
    upside = (fair_value / current_price - 1) * 100 if current_price > 0 else 0

    if confidence < 35:
        rating = "NISKA PEWNOŚĆ"
    elif margin >= 25:
        rating = "WYSOKI MARGINES BEZPIECZEŃSTWA"
    elif margin >= 12:
        rating = "ATRAKCYJNA WYCENA"
    elif margin >= 0:
        rating = "BLISKO WARTOŚCI GODZIWEJ"
    elif margin >= -15:
        rating = "LEKKO POWYŻEJ WARTOŚCI"
    else:
        rating = "DROGO WZGLĘDEM MODELU"

    return CompanyValuation(
        ticker=ticker,
        name=instrument["name"] or ticker,
        current_price=current_price,
        currency=instrument["currency"] or "",
        conservative_value=conservative,
        base_value=fair_value,
        optimistic_value=optimistic,
        fair_value=fair_value,
        margin_of_safety_pct=margin,
        upside_pct=upside,
        confidence=max(0, min(100, confidence)),
        rating=rating,
        methods=methods,
        warnings=list(dict.fromkeys(warnings))[:8],
        created_at=datetime.now().isoformat(timespec="seconds"),
    )


def value_portfolio(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT DISTINCT ticker
        FROM trades
        GROUP BY ticker
        HAVING SUM(CASE WHEN side='BUY' THEN quantity ELSE -quantity END)>0
        ORDER BY ticker
        """
    ).fetchall()

    results = []
    for row in rows:
        ticker = row["ticker"]
        try:
            valuation = value_company(connection, ticker)
            results.append(asdict(valuation))
        except Exception as exc:
            results.append(
                {
                    "ticker": ticker,
                    "name": ticker,
                    "current_price": 0.0,
                    "currency": "",
                    "conservative_value": 0.0,
                    "base_value": 0.0,
                    "optimistic_value": 0.0,
                    "fair_value": 0.0,
                    "margin_of_safety_pct": 0.0,
                    "upside_pct": 0.0,
                    "confidence": 0,
                    "rating": "BRAK WYCENY",
                    "methods": [],
                    "warnings": [str(exc)],
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                }
            )

    results.sort(
        key=lambda item: (
            item["margin_of_safety_pct"],
            item["confidence"],
        ),
        reverse=True,
    )
    return results


def save_valuation(
    connection: sqlite3.Connection,
    valuation: CompanyValuation | dict[str, Any],
) -> int:
    data = asdict(valuation) if isinstance(valuation, CompanyValuation) else valuation
    cursor = connection.execute(
        """
        INSERT INTO valuation_snapshots(
            created_at,ticker,company_name,current_price,currency,
            conservative_value,base_value,optimistic_value,fair_value,
            margin_of_safety_pct,upside_pct,confidence,rating,valuation_json
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            data["created_at"],
            data["ticker"],
            data["name"],
            data["current_price"],
            data["currency"],
            data["conservative_value"],
            data["base_value"],
            data["optimistic_value"],
            data["fair_value"],
            data["margin_of_safety_pct"],
            data["upside_pct"],
            data["confidence"],
            data["rating"],
            json.dumps(data, ensure_ascii=False),
        ),
    )
    connection.execute(
        """
        UPDATE watchlist
        SET
            fair_value = ?,
            fair_value_source = ?
        WHERE ticker = ?
        """,
        (
            data["fair_value"],
            fair_value_source.VALUATION_ENGINE,
            data["ticker"],
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def _valuation_snapshot_source(valuation_json: str) -> str:
    """Zwraca źródło snapshotu zapisane w valuation_json."""

    try:
        data = json.loads(valuation_json or "{}")
    except (TypeError, ValueError, json.JSONDecodeError):
        return fair_value_source.VALUATION_ENGINE

    source = str(data.get("source") or "").strip().upper()
    return source or fair_value_source.VALUATION_ENGINE


def valuation_history(
    connection: sqlite3.Connection,
    ticker: str = "",
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """
    Zwraca historię wycen przygotowaną dla GUI, wykresów i analiz.

    Zachowuje zgodność z dotychczasowym użyciem ``row["column"]``,
    a dodatkowo udostępnia pole ``source`` odczytane z valuation_json.
    Stare snapshoty bez jawnego źródła są traktowane jako
    ``VALUATION_ENGINE``.
    """

    normalized_ticker = str(ticker or "").strip().upper()
    default_limit = 200 if normalized_ticker else 500

    if limit is None:
        safe_limit = default_limit
    else:
        try:
            safe_limit = int(limit)
        except (TypeError, ValueError):
            safe_limit = default_limit
        safe_limit = max(1, min(safe_limit, 5000))

    if normalized_ticker:
        rows = connection.execute(
            """
            SELECT *
            FROM valuation_snapshots
            WHERE UPPER(TRIM(ticker)) = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (normalized_ticker, safe_limit),
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT *
            FROM valuation_snapshots
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()

    history: list[dict[str, Any]] = []

    for row in rows:
        item = dict(row)
        item["source"] = _valuation_snapshot_source(
            str(item.get("valuation_json") or "")
        )
        history.append(item)

    return history


def latest_valuation(connection: sqlite3.Connection, ticker: str):
    return connection.execute(
        """
        SELECT *
        FROM valuation_snapshots
        WHERE ticker=?
        ORDER BY created_at DESC,id DESC
        LIMIT 1
        """,
        (ticker,),
    ).fetchone()
