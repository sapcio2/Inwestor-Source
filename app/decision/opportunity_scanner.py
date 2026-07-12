from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
import json
import sqlite3
from typing import Any

from app.decision.analytics_engine import analyze_portfolio
from app.decision.valuation_engine import value_company


@dataclass
class Opportunity:
    ticker: str
    name: str
    market: str
    currency: str
    current_price: float
    in_portfolio: bool
    in_watchlist: bool
    technical_score: int
    fundamental_score: int
    valuation_score: int
    risk_score: int
    strategy_score: int
    opportunity_score: int
    confidence: int
    signal: str
    category: str
    reasons: list[str]
    warnings: list[str]
    updated_at: str


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _row(connection: sqlite3.Connection, sql: str, params: tuple[Any, ...]):
    try:
        return connection.execute(sql, params).fetchone()
    except sqlite3.OperationalError:
        return None


def _tracked_universe(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT DISTINCT i.ticker,i.name,i.market,i.currency,
               CASE WHEN p.ticker IS NOT NULL THEN 1 ELSE 0 END AS in_portfolio,
               CASE WHEN w.ticker IS NOT NULL THEN 1 ELSE 0 END AS in_watchlist
        FROM instruments i
        LEFT JOIN (
            SELECT ticker
            FROM trades
            GROUP BY ticker
            HAVING SUM(CASE WHEN side='BUY' THEN quantity ELSE -quantity END)>0
        ) p ON p.ticker=i.ticker
        LEFT JOIN watchlist w ON w.ticker=i.ticker AND w.enabled=1
        WHERE p.ticker IS NOT NULL OR w.ticker IS NOT NULL
        ORDER BY i.name,i.ticker
        """
    ).fetchall()


def _watch_signal(price: float, watch) -> tuple[str, int, list[str]]:
    if watch is None or price <= 0:
        return "BRAK STRATEGII", 40, ["brak poziomów zakupowych"]

    buy1 = _float(watch["buy1"])
    buy2 = _float(watch["buy2"])
    buy3 = _float(watch["buy3"])
    stop = _float(watch["stop_loss"])
    target = _float(watch["take_profit"])
    reasons = []

    if stop > 0 and price <= stop:
        return "STOP / WERYFIKUJ", 5, ["kurs poniżej stop-loss"]
    if target > 0 and price >= target:
        return "CEL / REDUKUJ", 35, ["kurs osiągnął poziom realizacji"]
    if buy3 > 0 and price <= buy3:
        return "KUP 3", 100, ["kurs w trzeciej strefie zakupu"]
    if buy2 > 0 and price <= buy2:
        return "KUP 2", 90, ["kurs w drugiej strefie zakupu"]
    if buy1 > 0 and price <= buy1:
        return "KUP 1", 80, ["kurs w pierwszej strefie zakupu"]
    if buy1 > 0 and price <= buy1 * 1.03:
        return "BLISKO ZAKUPU", 70, ["kurs do 3% od pierwszej strefy"]
    return "CZEKAJ", 45, ["kurs poza zaplanowaną strefą"]


def _valuation_component(connection: sqlite3.Connection, ticker: str):
    latest = _row(
        connection,
        """
        SELECT margin_of_safety_pct,confidence,rating,created_at
        FROM valuation_snapshots
        WHERE ticker=?
        ORDER BY created_at DESC,id DESC
        LIMIT 1
        """,
        (ticker,),
    )

    if latest is None:
        try:
            valuation = value_company(connection, ticker)
            margin = valuation.margin_of_safety_pct
            confidence = valuation.confidence
            rating = valuation.rating
        except Exception:
            return 50, 0, ["brak wiarygodnej wyceny"], []
    else:
        margin = _float(latest["margin_of_safety_pct"])
        confidence = int(latest["confidence"] or 0)
        rating = latest["rating"]

    score = 50 + margin * 1.2
    score = max(0, min(100, round(score)))
    positives = []
    warnings = []
    if margin >= 20:
        positives.append(f"margines bezpieczeństwa {margin:.1f}%")
    elif margin >= 10:
        positives.append(f"atrakcyjna wycena: margines {margin:.1f}%")
    elif margin < -15:
        warnings.append(f"kurs powyżej wartości godziwej o ok. {abs(margin):.1f}%")
    if confidence < 40:
        warnings.append("niska pewność wyceny")
    return score, confidence, positives, warnings


def scan_opportunities(connection: sqlite3.Connection) -> dict[str, Any]:
    portfolio = analyze_portfolio(connection)
    portfolio_map = {row["ticker"]: row for row in portfolio["positions"]}

    results: list[Opportunity] = []

    for instrument in _tracked_universe(connection):
        ticker = instrument["ticker"]
        quote = _row(
            connection,
            "SELECT price,quote_time FROM quotes WHERE ticker=?",
            (ticker,),
        )
        scanner = _row(
            connection,
            "SELECT * FROM scanner_results WHERE ticker=?",
            (ticker,),
        )
        fundamental = _row(
            connection,
            "SELECT * FROM fundamentals WHERE ticker=?",
            (ticker,),
        )
        watch = _row(
            connection,
            "SELECT * FROM watchlist WHERE ticker=? AND enabled=1",
            (ticker,),
        )
        price = _float(quote["price"]) if quote else 0.0

        technical = int(_float(scanner["score"], 50)) if scanner else 50
        fundamental_score = (
            int(_float(fundamental["fundamental_score"], 50))
            if fundamental else 50
        )
        valuation_score, valuation_confidence, valuation_reasons, valuation_warnings = (
            _valuation_component(connection, ticker)
        )
        signal, strategy_score, strategy_reasons = _watch_signal(price, watch)

        portfolio_row = portfolio_map.get(ticker)
        if portfolio_row:
            risk_score = int(portfolio_row["risk"]["score"])
            analytics_confidence = int(portfolio_row["confidence"])
            weight_pct = _float(portfolio_row["weight_pct"])
        else:
            risk_score = 75
            analytics_confidence = 0
            weight_pct = 0.0

        score = round(
            technical * 0.25
            + fundamental_score * 0.25
            + valuation_score * 0.25
            + risk_score * 0.15
            + strategy_score * 0.10
        )

        confidence_parts = []
        if scanner is not None:
            confidence_parts.append(100)
        if fundamental is not None:
            confidence_parts.append(100)
        if valuation_confidence > 0:
            confidence_parts.append(valuation_confidence)
        if watch is not None:
            confidence_parts.append(100)
        if quote is not None and price > 0:
            confidence_parts.append(100)
        confidence = (
            round(sum(confidence_parts) / 5)
            if confidence_parts else 0
        )
        if analytics_confidence > 0:
            confidence = round((confidence + analytics_confidence) / 2)

        reasons = []
        warnings = []
        reasons.extend(valuation_reasons)
        reasons.extend(strategy_reasons)

        if technical >= 75:
            reasons.append(f"silna technika: {technical}/100")
        elif technical < 45:
            warnings.append(f"słaba technika: {technical}/100")

        if fundamental_score >= 75:
            reasons.append(f"dobre fundamenty: {fundamental_score}/100")
        elif fundamental_score < 45:
            warnings.append(f"słabe fundamenty: {fundamental_score}/100")

        warnings.extend(valuation_warnings)

        if weight_pct >= 12:
            score -= 12
            warnings.append(f"pozycja ma już {weight_pct:.1f}% portfela")
        elif weight_pct >= 8:
            score -= 5
            warnings.append(f"pozycja waży {weight_pct:.1f}% portfela")

        if signal == "STOP / WERYFIKUJ":
            score = min(score, 35)
        if price <= 0:
            score = min(score, 25)
            warnings.append("brak aktualnego kursu")

        score = max(0, min(100, score))

        if confidence < 45:
            category = "UZUPEŁNIJ DANE"
        elif signal == "STOP / WERYFIKUJ" or risk_score < 40:
            category = "RYZYKO"
        elif score >= 82 and signal in {"KUP 1", "KUP 2", "KUP 3"}:
            category = "OKAZJA TERAZ"
        elif score >= 76 and signal in {"BLISKO ZAKUPU", "KUP 1", "KUP 2", "KUP 3"}:
            category = "BLISKO OKAZJI"
        elif score >= 70:
            category = "OBSERWUJ"
        elif instrument["in_portfolio"]:
            category = "TRZYMAJ / WERYFIKUJ"
        else:
            category = "NISKI PRIORYTET"

        results.append(
            Opportunity(
                ticker=ticker,
                name=instrument["name"] or ticker,
                market=instrument["market"] or "",
                currency=instrument["currency"] or "",
                current_price=price,
                in_portfolio=bool(instrument["in_portfolio"]),
                in_watchlist=bool(instrument["in_watchlist"]),
                technical_score=technical,
                fundamental_score=fundamental_score,
                valuation_score=valuation_score,
                risk_score=risk_score,
                strategy_score=strategy_score,
                opportunity_score=score,
                confidence=confidence,
                signal=signal,
                category=category,
                reasons=reasons[:6],
                warnings=warnings[:6],
                updated_at=datetime.now().isoformat(timespec="seconds"),
            )
        )

    results.sort(
        key=lambda item: (
            item.category == "OKAZJA TERAZ",
            item.opportunity_score,
            item.confidence,
        ),
        reverse=True,
    )

    groups = {
        "OKAZJA TERAZ": [],
        "BLISKO OKAZJI": [],
        "OBSERWUJ": [],
        "TRZYMAJ / WERYFIKUJ": [],
        "RYZYKO": [],
        "UZUPEŁNIJ DANE": [],
        "NISKI PRIORYTET": [],
    }
    for item in results:
        groups.setdefault(item.category, []).append(asdict(item))

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "count": len(results),
        "opportunities_now": len(groups["OKAZJA TERAZ"]),
        "near_opportunities": len(groups["BLISKO OKAZJI"]),
        "risk_count": len(groups["RYZYKO"]),
        "average_confidence": (
            round(sum(item.confidence for item in results) / len(results))
            if results else 0
        ),
        "groups": groups,
        "rows": [asdict(item) for item in results],
    }


def save_opportunity_scan(connection: sqlite3.Connection, scan: dict[str, Any]) -> int:
    cursor = connection.execute(
        """
        INSERT INTO opportunity_scans(
            created_at,instrument_count,opportunities_now,
            near_opportunities,risk_count,average_confidence,scan_json
        ) VALUES(?,?,?,?,?,?,?)
        """,
        (
            scan["created_at"],
            scan["count"],
            scan["opportunities_now"],
            scan["near_opportunities"],
            scan["risk_count"],
            scan["average_confidence"],
            json.dumps(scan, ensure_ascii=False),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def scan_history(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT id,created_at,instrument_count,opportunities_now,
               near_opportunities,risk_count,average_confidence
        FROM opportunity_scans
        ORDER BY created_at DESC,id DESC
        LIMIT 100
        """
    ).fetchall()
