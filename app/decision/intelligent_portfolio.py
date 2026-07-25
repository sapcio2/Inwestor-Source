from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, datetime
import json
import sqlite3
from typing import Any

from app.decision.analytics_engine import analyze_portfolio
from app.decision.capital_management import capital_plan
from app.decision.opportunity_scanner import scan_opportunities


@dataclass
class PortfolioPriorityItem:
    priority: int
    ticker: str
    name: str
    account_type: str
    action: str
    category: str
    score: int
    confidence: int
    current_price: float
    current_weight_pct: float
    recommended_amount_pln: float
    recommended_shares: int
    tranche_count: int
    event_days: int | None
    event_type: str
    valuation_margin_pct: float | None
    signal: str
    reasons: list[str]
    warnings: list[str]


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


def _upcoming_event(connection: sqlite3.Connection, ticker: str):
    row = _row(
        connection,
        """
        SELECT event_type,event_date
        FROM calendar_events
        WHERE ticker=?
          AND event_date>=?
          AND status NOT IN ('ZREALIZOWANE','ANULOWANE','PO TERMINIE')
        ORDER BY event_date
        LIMIT 1
        """,
        (ticker, date.today().isoformat()),
    )
    if row is None:
        return None, ""
    try:
        event_date = datetime.strptime(row["event_date"], "%Y-%m-%d").date()
        return (event_date - date.today()).days, row["event_type"]
    except Exception:
        return None, row["event_type"] or ""


def _latest_valuation(connection: sqlite3.Connection, ticker: str):
    row = _row(
        connection,
        """
        SELECT margin_of_safety_pct,confidence,rating
        FROM valuation_snapshots
        WHERE ticker=?
        ORDER BY created_at DESC,id DESC
        LIMIT 1
        """,
        (ticker,),
    )
    if row is None or int(row["confidence"] or 0) < 40:
        return None, "", 0
    return (
        _float(row["margin_of_safety_pct"]),
        row["rating"] or "",
        int(row["confidence"]),
    )


def _latest_strategy_insight(connection: sqlite3.Connection) -> str:
    row = _row(
        connection,
        """
        SELECT report_json
        FROM strategy_reports
        ORDER BY created_at DESC,id DESC
        LIMIT 1
        """,
        (),
    )
    if row is None:
        return ""
    try:
        report = json.loads(row["report_json"])
        insights = report.get("insights") or []
        return insights[0] if insights else ""
    except Exception:
        return ""


def _priority_action(
    *,
    opportunity_category: str,
    signal: str,
    capital_amount: float,
    weight_pct: float,
    max_weight_pct: float,
    event_days: int | None,
    risk_score: int,
    confidence: int,
    valuation_margin: float | None,
) -> tuple[str, int]:
    if confidence < 45:
        return "UZUPEŁNIJ DANE", 20
    if event_days is not None and event_days <= 1:
        return "POCZEKAJ NA WYDARZENIE", 35
    if signal == "STOP / WERYFIKUJ" or risk_score < 40:
        return "OGRANICZ RYZYKO", 100
    if signal == "CEL / REDUKUJ" and weight_pct >= max_weight_pct * 0.8:
        return "ROZWAŻ REDUKCJĘ", 92
    if weight_pct > max_weight_pct:
        return "NIE ZWIĘKSZAJ", 88
    if (
        opportunity_category == "OKAZJA TERAZ"
        and capital_amount > 0
        and signal in {"KUP 1", "KUP 2", "KUP 3"}
    ):
        return "KUP W TRANSZACH", 95
    if (
        opportunity_category == "BLISKO OKAZJI"
        and signal == "BLISKO ZAKUPU"
        and capital_amount > 0
    ):
        return "USTAW LIMIT", 82
    if valuation_margin is not None and valuation_margin < -20:
        return "NIE ZWIĘKSZAJ", 78
    if opportunity_category in {"OBSERWUJ", "TRZYMAJ / WERYFIKUJ"}:
        return "TRZYMAJ / OBSERWUJ", 60
    return "CZEKAJ", 45


def build_intelligent_portfolio(
    connection: sqlite3.Connection,
    available_cash: float,
) -> dict[str, Any]:
    portfolio = analyze_portfolio(connection)
    opportunities = scan_opportunities(connection)
    capital = capital_plan(connection, available_cash)

    opportunity_map = {row["ticker"]: row for row in opportunities["rows"]}
    capital_map = {row["ticker"]: row for row in capital["positions"]}

    priorities: list[PortfolioPriorityItem] = []

    for position in portfolio["positions"]:
        ticker = position["ticker"]
        opportunity = opportunity_map.get(ticker, {})
        capital_row = capital_map.get(ticker, {})
        event_days, event_type = _upcoming_event(connection, ticker)
        valuation_margin, valuation_rating, valuation_confidence = (
            _latest_valuation(connection, ticker)
        )

        max_weight = _float(capital_row.get("max_weight_pct"), 12.0)
        action, action_priority = _priority_action(
            opportunity_category=opportunity.get("category", ""),
            signal=opportunity.get("signal", position.get("watch_signal", "")),
            capital_amount=_float(capital_row.get("recommended_amount_pln")),
            weight_pct=_float(position["weight_pct"]),
            max_weight_pct=max_weight,
            event_days=event_days,
            risk_score=int(position["risk"]["score"]),
            confidence=int(position["confidence"]),
            valuation_margin=valuation_margin,
        )

        reasons = []
        warnings = []

        if opportunity:
            reasons.extend(opportunity.get("reasons", [])[:3])
            warnings.extend(opportunity.get("warnings", [])[:3])

        reasons.extend(position.get("key_reasons", [])[:3])
        warnings.extend(position.get("warnings", [])[:3])

        if _float(capital_row.get("recommended_amount_pln")) > 0:
            reasons.append(
                f"limit kapitałowy: "
                f"{_float(capital_row.get('recommended_amount_pln')):,.0f} zł"
            )
        if valuation_margin is not None:
            reasons.append(
                f"margines bezpieczeństwa: {valuation_margin:+.1f}%"
            )
        if event_days is not None:
            if event_days <= 7:
                warnings.append(
                    f"{event_type or 'wydarzenie'} za {event_days} dni"
                )
            else:
                reasons.append(
                    f"najbliższe wydarzenie za {event_days} dni"
                )

        if action == "KUP W TRANSZACH":
            action_priority += min(
                5,
                int(opportunity.get("opportunity_score", 0) / 20),
            )
        elif action in {"OGRANICZ RYZYKO", "ROZWAŻ REDUKCJĘ"}:
            action_priority += min(5, int(position["weight_pct"] / 5))

        score = int(opportunity.get("opportunity_score", position["total_score"]))
        confidence = round(
            (
                int(position["confidence"])
                + int(opportunity.get("confidence", position["confidence"]))
            ) / 2
        )

        priorities.append(
            PortfolioPriorityItem(
                priority=action_priority,
                ticker=ticker,
                name=position["name"],
                account_type=position["account_type"],
                action=action,
                category=opportunity.get("category", ""),
                score=score,
                confidence=confidence,
                current_price=_float(position["current_price"]),
                current_weight_pct=_float(position["weight_pct"]),
                recommended_amount_pln=_float(
                    capital_row.get("recommended_amount_pln")
                ),
                recommended_shares=int(
                    capital_row.get("recommended_shares", 0)
                ),
                tranche_count=int(capital_row.get("tranche_count", 0)),
                event_days=event_days,
                event_type=event_type,
                valuation_margin_pct=valuation_margin,
                signal=opportunity.get(
                    "signal",
                    position.get("watch_signal", ""),
                ),
                reasons=list(dict.fromkeys(reasons))[:7],
                warnings=list(dict.fromkeys(warnings))[:7],
            )
        )

    priorities.sort(
        key=lambda item: (
            item.priority,
            item.score,
            item.confidence,
        ),
        reverse=True,
    )

    for index, item in enumerate(priorities, start=1):
        item.priority = index

    action_counts: dict[str, int] = {}
    for item in priorities:
        action_counts[item.action] = action_counts.get(item.action, 0) + 1

    top_actions = [
        asdict(item)
        for item in priorities
        if item.action not in {"CZEKAJ", "TRZYMAJ / OBSERWUJ"}
    ][:7]

    strategy_insight = _latest_strategy_insight(connection)

    briefing_lines = [
        f"Portfel: {portfolio['total_value']:,.2f} zł, "
        f"wynik {portfolio['total_gain']:+,.2f} zł.",
        f"Ocena portfela: {portfolio['portfolio_score']}/100, "
        f"pewność danych {portfolio['confidence']}%.",
        f"Gotówka: {available_cash:,.2f} zł, "
        f"rezerwa {capital['reserve']:,.2f} zł, "
        f"planowane zakupy {capital['planned']:,.2f} zł.",
    ]
    if top_actions:
        briefing_lines.append(
            f"Najwyższy priorytet: {top_actions[0]['ticker']} — "
            f"{top_actions[0]['action']}."
        )
    if strategy_insight:
        briefing_lines.append(f"Wniosek z historii: {strategy_insight}")
    if portfolio["warnings"]:
        briefing_lines.extend(portfolio["warnings"][:2])

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "portfolio_value": portfolio["total_value"],
        "portfolio_gain": portfolio["total_gain"],
        "portfolio_score": portfolio["portfolio_score"],
        "confidence": portfolio["confidence"],
        "available_cash": available_cash,
        "reserve": capital["reserve"],
        "planned": capital["planned"],
        "remaining": capital["remaining"],
        "action_counts": action_counts,
        "top_actions": top_actions,
        "priorities": [asdict(item) for item in priorities],
        "briefing": briefing_lines,
    }


def save_intelligent_plan(
    connection: sqlite3.Connection,
    plan: dict[str, Any],
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO intelligent_portfolio_plans(
            created_at,portfolio_value_pln,portfolio_score,confidence,
            available_cash,reserve_pln,planned_pln,plan_json
        ) VALUES(?,?,?,?,?,?,?,?)
        """,
        (
            plan["created_at"],
            plan["portfolio_value"],
            plan["portfolio_score"],
            plan["confidence"],
            plan["available_cash"],
            plan["reserve"],
            plan["planned"],
            json.dumps(plan, ensure_ascii=False),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def intelligent_plan_history(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT id,created_at,portfolio_value_pln,portfolio_score,
               confidence,available_cash,reserve_pln,planned_pln
        FROM intelligent_portfolio_plans
        ORDER BY created_at DESC,id DESC
        LIMIT 100
        """
    ).fetchall()
