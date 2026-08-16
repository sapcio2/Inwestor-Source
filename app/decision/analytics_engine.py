from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, datetime
import json
import sqlite3
from typing import Any

from app.decision.helpers import fetch_one, safe_float
from app.portfolio.positions import valued_positions


@dataclass
class DimensionScore:
    name: str
    score: int
    available: bool
    reasons: list[str]


@dataclass
class PositionAnalysis:
    ticker: str
    name: str
    account_type: str
    currency: str
    shares: float
    avg_price: float
    current_price: float
    value_pln: float
    unrealized_pln: float
    return_pct: float
    weight_pct: float
    quality: DimensionScore
    valuation: DimensionScore
    technical: DimensionScore
    risk: DimensionScore
    strategy: DimensionScore
    total_score: int
    confidence: int
    decision: str
    watch_signal: str
    key_reasons: list[str]
    warnings: list[str]
    data_age: str


DEFAULT_WEIGHTS = {
    "quality": 0.25,
    "valuation": 0.20,
    "technical": 0.20,
    "risk": 0.20,
    "strategy": 0.15,
}


def _clamp(value: float) -> int:
    return max(0, min(100, round(value)))

def _rows(
    connection: sqlite3.Connection,
    sql: str,
    params: tuple[Any, ...],
):
    try:
        return connection.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        return []


def _setting(
    connection: sqlite3.Connection,
    key: str,
    default: float,
) -> float:
    try:
        row = connection.execute(
            "SELECT value FROM analytics_settings WHERE key=?",
            (key,),
        ).fetchone()
        return float(row["value"]) if row else default
    except (sqlite3.OperationalError, TypeError, ValueError):
        return default


def _quality_score(fundamental) -> DimensionScore:
    if fundamental is None:
        return DimensionScore(
            "Jakość",
            50,
            False,
            ["brak danych fundamentalnych"],
        )

    score = 50.0
    reasons: list[str] = []

    roe = safe_float(fundamental["roe"])
    net_margin = safe_float(fundamental["net_margin"])
    revenue_growth = safe_float(fundamental["revenue_growth"])
    earnings_growth = safe_float(fundamental["earnings_growth"])
    debt = safe_float(fundamental["debt_to_equity"])
    current_ratio = safe_float(fundamental["current_ratio"])
    fcf = safe_float(fundamental["free_cash_flow"])
    op_cash = safe_float(fundamental["operating_cash_flow"])

    if roe >= 20:
        score += 15
        reasons.append("ROE powyżej 20%")
    elif roe >= 12:
        score += 9
        reasons.append("ROE na dobrym poziomie")
    elif roe > 0:
        score += 2
    elif roe < 0:
        score -= 15
        reasons.append("ujemne ROE")

    if net_margin >= 15:
        score += 12
        reasons.append("wysoka marża netto")
    elif net_margin >= 7:
        score += 7
        reasons.append("dodatnia marża netto")
    elif net_margin < 0:
        score -= 15
        reasons.append("ujemna marża netto")

    if revenue_growth >= 10:
        score += 8
        reasons.append("wzrost przychodów")
    elif revenue_growth < -5:
        score -= 8
        reasons.append("spadek przychodów")

    if earnings_growth >= 10:
        score += 8
        reasons.append("wzrost zysku")
    elif earnings_growth < -10:
        score -= 10
        reasons.append("spadek zysku")

    if 0 < debt <= 60:
        score += 7
        reasons.append("kontrolowane zadłużenie")
    elif debt > 150:
        score -= 12
        reasons.append("wysokie zadłużenie")

    if current_ratio >= 1.2:
        score += 4
    elif 0 < current_ratio < 0.8:
        score -= 6
        reasons.append("niska płynność bieżąca")

    if fcf > 0 and op_cash > 0:
        score += 6
        reasons.append("dodatnie przepływy pieniężne")
    elif fcf < 0:
        score -= 6
        reasons.append("ujemny wolny przepływ pieniężny")

    provider_score = safe_float(fundamental["fundamental_score"])
    if provider_score > 0:
        score = score * 0.55 + provider_score * 0.45

    return DimensionScore("Jakość", _clamp(score), True, reasons[:5])


def _valuation_score(fundamental) -> DimensionScore:
    if fundamental is None:
        return DimensionScore(
            "Wycena",
            50,
            False,
            ["brak danych do oceny wyceny"],
        )

    score = 55.0
    reasons: list[str] = []

    pe = safe_float(fundamental["pe"])
    pb = safe_float(fundamental["pb"])
    ev = safe_float(fundamental["ev_ebitda"])
    dividend = safe_float(fundamental["dividend_yield"])
    payout = safe_float(fundamental["payout_ratio"])

    if pe > 0:
        if pe <= 10:
            score += 18
            reasons.append("niski wskaźnik C/Z")
        elif pe <= 16:
            score += 11
            reasons.append("umiarkowany wskaźnik C/Z")
        elif pe <= 25:
            score += 2
        elif pe > 40:
            score -= 15
            reasons.append("wysoki wskaźnik C/Z")
    else:
        score -= 8
        reasons.append("brak dodatniego C/Z")

    if ev > 0:
        if ev <= 7:
            score += 14
            reasons.append("atrakcyjne EV/EBITDA")
        elif ev <= 11:
            score += 8
        elif ev > 18:
            score -= 12
            reasons.append("wysokie EV/EBITDA")

    if pb > 0:
        if pb <= 1.5:
            score += 8
        elif pb > 6:
            score -= 8
            reasons.append("wysokie C/WK")

    if dividend >= 4:
        score += 8
        reasons.append("atrakcyjna stopa dywidendy")
    elif dividend >= 2:
        score += 4

    if payout > 100:
        score -= 8
        reasons.append("wypłata dywidendy przekracza zysk")

    return DimensionScore("Wycena", _clamp(score), True, reasons[:5])


def _technical_score(scanner, current_price: float) -> DimensionScore:
    if scanner is None:
        return DimensionScore(
            "Technika",
            50,
            False,
            ["brak aktualnego wyniku skanera"],
        )

    score = safe_float(scanner["score"], 50)
    reasons: list[str] = []

    ema20 = safe_float(scanner["ema20"])
    ema50 = safe_float(scanner["ema50"])
    ema200 = safe_float(scanner["ema200"])
    rsi = safe_float(scanner["rsi"])
    macd = safe_float(scanner["macd"])
    macd_signal = safe_float(scanner["macd_signal"])
    support = safe_float(scanner["support"])
    resistance = safe_float(scanner["resistance"])
    volume_ratio = safe_float(scanner["volume_ratio"])

    if current_price > 0 and ema200 > 0:
        if current_price > ema200:
            score += 8
            reasons.append("kurs powyżej EMA200")
        else:
            score -= 12
            reasons.append("kurs poniżej EMA200")

    if ema20 > ema50 > ema200 > 0:
        score += 8
        reasons.append("korzystny układ średnich")
    elif ema20 < ema50 and ema50 < ema200:
        score -= 8
        reasons.append("spadkowy układ średnich")

    if 40 <= rsi <= 62:
        score += 6
        reasons.append("RSI w neutralnej strefie")
    elif rsi < 30:
        score += 3
        reasons.append("RSI wskazuje wyprzedanie")
    elif rsi > 72:
        score -= 8
        reasons.append("RSI wskazuje wykupienie")

    if macd > macd_signal:
        score += 4
    else:
        score -= 3

    if support > 0 and current_price > 0:
        distance = (current_price / support - 1) * 100
        if 0 <= distance <= 5:
            score += 7
            reasons.append("kurs blisko wsparcia")
        elif distance > 20:
            score -= 3

    if resistance > current_price > 0:
        upside = (resistance / current_price - 1) * 100
        if upside >= 15:
            score += 5
            reasons.append("istotny potencjał do oporu")

    if volume_ratio >= 1.5:
        score += 4
        reasons.append("podwyższony wolumen")

    return DimensionScore("Technika", _clamp(score), True, reasons[:5])


def _watch_signal(price: float, watch) -> str:
    if watch is None or price <= 0:
        return "BRAK STRATEGII"

    stop = safe_float(watch["stop_loss"])
    take = safe_float(watch["take_profit"])
    buy1 = safe_float(watch["buy1"])
    buy2 = safe_float(watch["buy2"])
    buy3 = safe_float(watch["buy3"])

    if stop > 0 and price <= stop:
        return "STOP / WERYFIKUJ"
    if take > 0 and price >= take:
        return "CEL / REDUKUJ"
    if buy3 > 0 and price <= buy3:
        return "KUP 3"
    if buy2 > 0 and price <= buy2:
        return "KUP 2"
    if buy1 > 0 and price <= buy1:
        return "KUP 1"
    if buy1 > 0 and price <= buy1 * 1.03:
        return "BLISKO ZAKUPU"
    return "CZEKAJ"


def _strategy_score(
    signal: str,
    weight_pct: float,
    target_weight: float,
) -> DimensionScore:
    score = 50.0
    reasons: list[str] = []

    if signal == "KUP 3":
        score += 25
        reasons.append("kurs w trzeciej strefie zakupu")
    elif signal == "KUP 2":
        score += 20
        reasons.append("kurs w drugiej strefie zakupu")
    elif signal == "KUP 1":
        score += 15
        reasons.append("kurs w pierwszej strefie zakupu")
    elif signal == "BLISKO ZAKUPU":
        score += 8
        reasons.append("kurs blisko pierwszej strefy zakupu")
    elif signal == "STOP / WERYFIKUJ":
        score -= 35
        reasons.append("naruszony poziom stop")
    elif signal == "CEL / REDUKUJ":
        score -= 8
        reasons.append("osiągnięty poziom realizacji celu")
    elif signal == "BRAK STRATEGII":
        reasons.append("brak poziomów strategii")

    if target_weight > 0:
        if weight_pct > target_weight * 1.25:
            score -= 18
            reasons.append("waga wyraźnie przekracza cel")
        elif weight_pct > target_weight:
            score -= 8
            reasons.append("waga powyżej celu")
        elif weight_pct < target_weight * 0.7:
            score += 6
            reasons.append("pozycja poniżej wagi docelowej")

    return DimensionScore(
        "Strategia",
        _clamp(score),
        signal != "BRAK STRATEGII" or target_weight > 0,
        reasons[:5],
    )


def _risk_score(
    *,
    weight_pct: float,
    max_position_pct: float,
    liquidity_risk: str,
    beta: float,
    quote_available: bool,
    high_alerts: int,
    event_days: int | None,
    return_pct: float,
) -> DimensionScore:
    score = 85.0
    reasons: list[str] = []

    if weight_pct > max_position_pct * 1.5:
        score -= 35
        reasons.append("bardzo duża koncentracja pozycji")
    elif weight_pct > max_position_pct:
        score -= 20
        reasons.append("waga przekracza limit pozycji")
    elif weight_pct > max_position_pct * 0.8:
        score -= 8
        reasons.append("waga blisko limitu")

    if liquidity_risk.upper() in {"WYSOKIE", "HIGH"}:
        score -= 20
        reasons.append("wysokie ryzyko płynności")
    elif liquidity_risk.upper() in {"PODWYŻSZONE", "MEDIUM"}:
        score -= 10
        reasons.append("podwyższone ryzyko płynności")

    if beta > 1.5:
        score -= 10
        reasons.append("wysoka zmienność względem rynku")
    elif 0 < beta < 0.8:
        score += 4

    if not quote_available:
        score -= 25
        reasons.append("brak aktualnego kursu")

    if high_alerts:
        score -= min(25, high_alerts * 10)
        reasons.append(f"{high_alerts} alert(y) wysokiego priorytetu")

    if event_days is not None and event_days <= 1:
        score -= 15
        reasons.append("ważne wydarzenie dziś lub jutro")
    elif event_days is not None and event_days <= 3:
        score -= 10
        reasons.append("ważne wydarzenie w ciągu 3 dni")
    elif event_days is not None and event_days <= 7:
        score -= 5
        reasons.append("wydarzenie w ciągu 7 dni")

    if return_pct < -20:
        score -= 8
        reasons.append("duża strata niezrealizowana")

    return DimensionScore("Ryzyko", _clamp(score), True, reasons[:5])


def _confidence(dimensions: list[DimensionScore], quote_available: bool) -> int:
    available = sum(1 for dimension in dimensions if dimension.available)
    confidence = available / len(dimensions) * 90
    if quote_available:
        confidence += 10
    return _clamp(confidence)


def _decision(
    total: int,
    confidence: int,
    signal: str,
    risk_score: int,
    weight_pct: float,
    max_position_pct: float,
) -> str:
    if confidence < 45:
        return "UZUPEŁNIJ DANE"
    if signal == "STOP / WERYFIKUJ" or risk_score < 40:
        return "WERYFIKUJ / OGRANICZ RYZYKO"
    if signal == "CEL / REDUKUJ" and weight_pct > max_position_pct * 0.8:
        return "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ"
    if weight_pct > max_position_pct * 1.25:
        return "NIE ZWIĘKSZAJ"
    if total >= 82 and signal in {"KUP 1", "KUP 2", "KUP 3"}:
        return "DOKUPUJ ZGODNIE Z PLANEM"
    if total >= 78:
        return "TRZYMAJ"
    if total >= 65:
        return "OBSERWUJ"
    return "WERYFIKUJ"



def _valuation_adjustment(connection: sqlite3.Connection, ticker: str):
    try:
        row = connection.execute(
            """
            SELECT margin_of_safety_pct,confidence,rating
            FROM valuation_snapshots
            WHERE ticker=?
            ORDER BY created_at DESC,id DESC
            LIMIT 1
            """,
            (ticker,),
        ).fetchone()
    except sqlite3.OperationalError:
        return 0, [], []

    if row is None or int(row["confidence"] or 0) < 40:
        return 0, [], []

    margin = safe_float(row["margin_of_safety_pct"])
    positives = []
    warnings = []
    adjustment = 0

    if margin >= 25:
        adjustment = 12
        positives.append("Wycena: wysoki margines bezpieczeństwa")
    elif margin >= 12:
        adjustment = 7
        positives.append("Wycena: atrakcyjna względem wartości godziwej")
    elif margin < -20:
        adjustment = -12
        warnings.append("Wycena: kurs wyraźnie powyżej wartości godziwej")
    elif margin < -10:
        adjustment = -6
        warnings.append("Wycena: ograniczony margines bezpieczeństwa")

    return adjustment, positives, warnings


def _analytics_watchlist_row(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    user_id: int | None = None,
):
    base = fetch_one(
        connection,
        """
        SELECT *
        FROM watchlist
        WHERE UPPER(market)=?
          AND UPPER(ticker)=UPPER(?)
        LIMIT 1
        """,
        (str(market or "").strip().upper(), ticker),
    )
    if base is None or user_id is None:
        return base

    try:
        private = connection.execute(
            """
            SELECT *
            FROM user_watchlist_settings
            WHERE user_id=?
              AND watchlist_id=?
            LIMIT 1
            """,
            (int(user_id), int(base["id"])),
        ).fetchone()
    except sqlite3.OperationalError:
        return None

    if private is None:
        return None

    merged = dict(base)
    for key in (
        "enabled", "group_name", "buy1", "buy2", "buy3",
        "fair_value", "fair_value_source", "stop_loss",
        "take_profit", "target_weight", "notes",
    ):
        if key in private.keys():
            merged[key] = private[key]
    return merged


def _analytics_active_alerts(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    user_id: int | None = None,
) -> list[sqlite3.Row]:
    if user_id is None:
        return _rows(
            connection,
            """
            SELECT priority,title
            FROM alerts
            WHERE ticker=?
              AND status IN ('NOWY','POTWIERDZONY')
            """,
            (ticker,),
        )

    try:
        return connection.execute(
            """
            SELECT a.priority,a.title
            FROM alerts a
            JOIN alert_owners o
              ON o.alert_id=a.id
             AND o.user_id=?
            WHERE a.ticker=?
              AND a.status IN ('NOWY','POTWIERDZONY')
            ORDER BY a.priority,a.last_seen DESC
            """,
            (int(user_id), ticker),
        ).fetchall()
    except sqlite3.OperationalError:
        return []


def _analytics_next_event(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    user_id: int | None = None,
):
    if user_id is None:
        return fetch_one(
            connection,
            """
            SELECT event_date,event_type
            FROM calendar_events
            WHERE ticker=?
              AND event_date>=?
              AND status NOT IN ('ZREALIZOWANE','ANULOWANE')
            ORDER BY event_date
            LIMIT 1
            """,
            (ticker, date.today().isoformat()),
        )

    try:
        return connection.execute(
            """
            SELECT e.event_date,e.event_type
            FROM calendar_events e
            JOIN calendar_event_owners o
              ON o.calendar_event_id=e.id
             AND o.user_id=?
            WHERE e.ticker=?
              AND e.event_date>=?
              AND e.status NOT IN ('ZREALIZOWANE','ANULOWANE')
            ORDER BY e.event_date
            LIMIT 1
            """,
            (int(user_id), ticker, date.today().isoformat()),
        ).fetchone()
    except sqlite3.OperationalError:
        return None


def analyze_position(
    connection: sqlite3.Connection,
    position: dict[str, Any],
    total_value: float,
    user_id: int | None = None,
) -> PositionAnalysis:
    ticker = position["ticker"]
    current_price = safe_float(position["current_price"])
    value_pln = safe_float(position["value_pln"])
    weight_pct = value_pln / total_value * 100 if total_value > 0 else 0.0

    fundamental = fetch_one(
        connection,
        "SELECT * FROM fundamentals WHERE ticker=?",
        (ticker,),
    )
    market = str(position["market"] or "").strip().upper()

    scanner = fetch_one(
        connection,
        "SELECT * FROM scanner_results WHERE UPPER(market)=? AND UPPER(ticker)=UPPER(?)",
        (market, ticker),
    )
    watch = _analytics_watchlist_row(
        connection,
        market=market,
        ticker=ticker,
        user_id=user_id,
    )

    max_position_pct = _setting(connection, "max_position_pct", 12.0)
    if max_position_pct <= 0:
        max_position_pct = 12.0

    try:
        risk_row = connection.execute(
            "SELECT value FROM risk_settings WHERE key='max_position_pct'"
        ).fetchone()
        if risk_row:
            max_position_pct = safe_float(risk_row["value"], max_position_pct)
    except sqlite3.OperationalError:
        pass

    active_alerts = _analytics_active_alerts(
        connection,
        ticker=ticker,
        user_id=user_id,
    )
    high_alerts = sum(1 for alert in active_alerts if int(alert["priority"]) <= 2)

    event = _analytics_next_event(
        connection,
        ticker=ticker,
        user_id=user_id,
    )
    event_days = None
    if event is not None:
        try:
            event_day = datetime.strptime(event["event_date"], "%Y-%m-%d").date()
            event_days = (event_day - date.today()).days
        except Exception:
            event_days = None

    signal = _watch_signal(current_price, watch)
    target_weight = safe_float(watch["target_weight"]) if watch is not None else 0.0
    beta = safe_float(fundamental["beta"]) if fundamental is not None else 0.0

    quality = _quality_score(fundamental)
    valuation = _valuation_score(fundamental)
    technical = _technical_score(scanner, current_price)
    risk = _risk_score(
        weight_pct=weight_pct,
        max_position_pct=max_position_pct,
        liquidity_risk=str(position["liquidity_risk"]),
        beta=beta,
        quote_available=current_price > 0,
        high_alerts=high_alerts,
        event_days=event_days,
        return_pct=safe_float(position["return_pct"]),
    )
    strategy = _strategy_score(signal, weight_pct, target_weight)

    dimensions = [quality, valuation, technical, risk, strategy]
    weights = DEFAULT_WEIGHTS.copy()
    weighted_total = sum(
        dimension.score * weights[key]
        for key, dimension in (
            ("quality", quality),
            ("valuation", valuation),
            ("technical", technical),
            ("risk", risk),
            ("strategy", strategy),
        )
    )
    valuation_adjustment, valuation_positives, valuation_warnings = (
        _valuation_adjustment(connection, ticker)
    )
    total_score = _clamp(weighted_total + valuation_adjustment)
    confidence = _confidence(dimensions, current_price > 0)
    decision = _decision(
        total_score,
        confidence,
        signal,
        risk.score,
        weight_pct,
        max_position_pct,
    )

    positives: list[tuple[int, str]] = []
    warnings: list[str] = []
    for dimension in dimensions:
        for reason in dimension.reasons:
            if dimension.score >= 65:
                positives.append((dimension.score, f"{dimension.name}: {reason}"))
            elif dimension.score < 50:
                warnings.append(f"{dimension.name}: {reason}")

    if high_alerts:
        warnings.append(f"Alerty: {high_alerts} alert(y) priorytetu 1–2")
    positives.extend((100, item) for item in valuation_positives)
    warnings.extend(valuation_warnings)
    if event_days is not None and event_days <= 7:
        warnings.append(
            f"Kalendarz: wydarzenie za {event_days} dni"
        )
    if weight_pct > max_position_pct:
        warnings.append(
            f"Ryzyko: waga {weight_pct:.1f}% przekracza limit "
            f"{max_position_pct:.1f}%"
        )

    positives.sort(reverse=True)
    key_reasons = [reason for _, reason in positives[:4]]
    if not key_reasons:
        key_reasons = ["brak silnych pozytywnych sygnałów w dostępnych danych"]

    data_dates = []
    if scanner is not None:
        data_dates.append(str(scanner["scan_time"]))
    if fundamental is not None:
        data_dates.append(str(fundamental["updated_at"]))
    data_age = max(data_dates) if data_dates else str(position.get("quote_time", ""))

    return PositionAnalysis(
        ticker=ticker,
        name=position["name"],
        account_type=position["account_type"],
        currency=position["currency"],
        shares=safe_float(position["shares"]),
        avg_price=safe_float(position["avg_price"]),
        current_price=current_price,
        value_pln=value_pln,
        unrealized_pln=safe_float(position["unrealized_pln"]),
        return_pct=safe_float(position["return_pct"]),
        weight_pct=weight_pct,
        quality=quality,
        valuation=valuation,
        technical=technical,
        risk=risk,
        strategy=strategy,
        total_score=total_score,
        confidence=confidence,
        decision=decision,
        watch_signal=signal,
        key_reasons=key_reasons,
        warnings=warnings[:6],
        data_age=data_age,
    )


def analyze_portfolio(
    connection: sqlite3.Connection,
    user_id: int | None = None,
) -> dict[str, Any]:
    raw_positions = valued_positions(connection, user_id=user_id)
    total_value = sum(safe_float(row["value_pln"]) for row in raw_positions)
    total_gain = sum(safe_float(row["unrealized_pln"]) for row in raw_positions)

    analyses = [
        analyze_position(
            connection,
            dict(position),
            total_value,
            user_id=user_id,
        )
        for position in raw_positions
    ]
    analyses.sort(
        key=lambda item: (item.total_score, item.value_pln),
        reverse=True,
    )

    weighted_score = (
        sum(item.total_score * item.value_pln for item in analyses) / total_value
        if total_value > 0 else 0.0
    )
    weighted_confidence = (
        sum(item.confidence * item.value_pln for item in analyses) / total_value
        if total_value > 0 else 0.0
    )

    groups = {
        "buy": [],
        "hold": [],
        "watch": [],
        "risk": [],
    }
    for item in analyses:
        if item.decision == "DOKUPUJ ZGODNIE Z PLANEM":
            groups["buy"].append(item)
        elif item.decision == "TRZYMAJ":
            groups["hold"].append(item)
        elif item.decision == "OBSERWUJ":
            groups["watch"].append(item)
        else:
            groups["risk"].append(item)

    largest = max(analyses, key=lambda item: item.weight_pct) if analyses else None
    best = analyses[0] if analyses else None

    portfolio_warnings: list[str] = []
    if largest and largest.weight_pct > 20:
        portfolio_warnings.append(
            f"Największa pozycja {largest.ticker} stanowi "
            f"{largest.weight_pct:.1f}% portfela."
        )
    low_confidence = [item for item in analyses if item.confidence < 60]
    if low_confidence:
        portfolio_warnings.append(
            f"{len(low_confidence)} pozycje mają niepełne dane analityczne."
        )
    if groups["risk"]:
        portfolio_warnings.append(
            f"{len(groups['risk'])} pozycji wymaga weryfikacji lub ograniczenia ryzyka."
        )

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "total_value": total_value,
        "total_gain": total_gain,
        "return_pct": (
            total_gain / (total_value - total_gain) * 100
            if total_value - total_gain > 0 else 0.0
        ),
        "portfolio_score": _clamp(weighted_score),
        "confidence": _clamp(weighted_confidence),
        "position_count": len(analyses),
        "best": asdict(best) if best else None,
        "largest": asdict(largest) if largest else None,
        "groups": {
            key: [asdict(item) for item in values]
            for key, values in groups.items()
        },
        "warnings": portfolio_warnings,
        "positions": [asdict(item) for item in analyses],
    }


def save_snapshot(
    connection: sqlite3.Connection,
    analysis: dict[str, Any],
    user_id: int | None = None,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO analytics_snapshots(
            created_at,portfolio_value_pln,portfolio_gain_pln,
            portfolio_score,confidence,position_count,analysis_json
        ) VALUES(?,?,?,?,?,?,?)
        """,
        (
            analysis["created_at"],
            analysis["total_value"],
            analysis["total_gain"],
            analysis["portfolio_score"],
            analysis["confidence"],
            analysis["position_count"],
            json.dumps(analysis, ensure_ascii=False),
        ),
    )
    snapshot_id = int(cursor.lastrowid)
    if user_id is not None:
        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='analytics_snapshot_owners' LIMIT 1"
        ).fetchone()
        if owner_table is not None:
            connection.execute(
                "INSERT OR REPLACE INTO analytics_snapshot_owners("
                "analytics_snapshot_id,user_id) VALUES(?,?)",
                (snapshot_id, int(user_id)),
            )
    connection.commit()
    return snapshot_id


def snapshot_history(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    limit: int = 100,
):
    safe_limit = max(1, min(500, int(limit or 100)))
    try:
        if user_id is None:
            return connection.execute(
                """
                SELECT id,created_at,portfolio_value_pln,portfolio_gain_pln,
                       portfolio_score,confidence,position_count,analysis_json
                FROM analytics_snapshots
                ORDER BY id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()

        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='analytics_snapshot_owners' LIMIT 1"
        ).fetchone()
        if owner_table is None:
            return []

        return connection.execute(
            """
            SELECT s.id,s.created_at,s.portfolio_value_pln,s.portfolio_gain_pln,
                   s.portfolio_score,s.confidence,s.position_count,s.analysis_json
            FROM analytics_snapshots s
            JOIN analytics_snapshot_owners o
              ON o.analytics_snapshot_id=s.id
             AND o.user_id=?
            ORDER BY s.id DESC
            LIMIT ?
            """,
            (int(user_id), safe_limit),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
