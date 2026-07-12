from __future__ import annotations

from datetime import date, datetime, timedelta
import json
import sqlite3
from typing import Any

from app.decision.intelligent_portfolio import build_intelligent_portfolio
from app.services.performance import (
    benchmark_frame,
    benchmark_returns,
    normalized_comparison,
    performance_metrics,
    snapshot_frame,
)
from app.services.events_center import event_center


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _row(connection: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()):
    try:
        return connection.execute(sql, params).fetchone()
    except sqlite3.OperationalError:
        return None


def _weekly_performance(connection: sqlite3.Connection) -> dict[str, Any]:
    frame = snapshot_frame(connection)
    if frame.empty or len(frame) < 2:
        return {
            "portfolio_return_pct": None,
            "benchmark_name": "",
            "benchmark_return_pct": None,
            "difference_pp": None,
        }

    end = frame.index[-1]
    start = end - timedelta(days=7)
    week = frame[frame.index >= start]
    if len(week) < 2:
        return {
            "portfolio_return_pct": None,
            "benchmark_name": "",
            "benchmark_return_pct": None,
            "difference_pp": None,
        }

    portfolio_return = (week["value"].iloc[-1] / week["value"].iloc[0] - 1) * 100

    benchmark_name = "WIG"
    benchmark = benchmark_frame(connection, benchmark_name)
    if benchmark.empty:
        return {
            "portfolio_return_pct": portfolio_return,
            "benchmark_name": "",
            "benchmark_return_pct": None,
            "difference_pp": None,
        }

    aligned = benchmark.reindex(week.index, method="ffill").bfill()
    if len(aligned) < 2 or aligned.iloc[0] <= 0:
        return {
            "portfolio_return_pct": portfolio_return,
            "benchmark_name": "",
            "benchmark_return_pct": None,
            "difference_pp": None,
        }

    benchmark_return = (aligned.iloc[-1] / aligned.iloc[0] - 1) * 100
    return {
        "portfolio_return_pct": portfolio_return,
        "benchmark_name": benchmark_name,
        "benchmark_return_pct": benchmark_return,
        "difference_pp": portfolio_return - benchmark_return,
    }


def _market_temperature(connection: sqlite3.Connection) -> dict[str, Any]:
    rows = connection.execute(
        """
        SELECT score,trend,rsi
        FROM scanner_results
        WHERE scan_time=(
            SELECT MAX(scan_time) FROM scanner_results
        )
        """
    ).fetchall()

    if not rows:
        return {
            "score": 50,
            "label": "BRAK DANYCH",
            "reasons": ["brak aktualnego skanu rynku"],
        }

    average_score = sum(_float(row["score"], 50) for row in rows) / len(rows)
    bullish = sum(
        1 for row in rows
        if str(row["trend"]).upper() in {"WZROSTOWY", "UP", "BULLISH"}
    )
    overbought = sum(1 for row in rows if _float(row["rsi"]) >= 70)

    score = average_score
    score += min(10, bullish / len(rows) * 10)
    score -= min(10, overbought / len(rows) * 10)
    score = max(0, min(100, round(score)))

    if score >= 70:
        label = "SPRZYJAJĄCY"
    elif score >= 55:
        label = "NEUTRALNY PLUS"
    elif score >= 40:
        label = "NEUTRALNY"
    else:
        label = "OSTROŻNY"

    reasons = [
        f"średnia ocena skanera: {average_score:.1f}/100",
        f"trend wzrostowy: {bullish}/{len(rows)} instrumentów",
        f"RSI powyżej 70: {overbought}/{len(rows)} instrumentów",
    ]
    return {"score": score, "label": label, "reasons": reasons}


def _conditional_plan(priorities: list[dict[str, Any]]) -> list[dict[str, str]]:
    conditions = []
    for row in priorities:
        ticker = row["ticker"]
        action = row["action"]
        signal = row["signal"]
        price = _float(row["current_price"])

        if action == "KUP W TRANSZACH":
            conditions.append(
                {
                    "ticker": ticker,
                    "condition": f"jeżeli kurs pozostanie w strefie {signal}",
                    "action": (
                        f"kup {row['recommended_shares']} szt. w "
                        f"{max(1, row['tranche_count'])} transzach"
                    ),
                }
            )
        elif action == "USTAW LIMIT":
            conditions.append(
                {
                    "ticker": ticker,
                    "condition": "jeżeli kurs wejdzie w strefę KUP 1",
                    "action": (
                        f"ustaw zlecenie limit na ok. "
                        f"{row['recommended_shares']} szt."
                    ),
                }
            )
        elif action == "POCZEKAJ NA WYDARZENIE":
            conditions.append(
                {
                    "ticker": ticker,
                    "condition": (
                        f"po wydarzeniu: {row['event_type']}"
                        if row["event_type"] else "po najbliższym wydarzeniu"
                    ),
                    "action": "przelicz ocenę i dopiero wtedy podejmij decyzję",
                }
            )
        elif action in {"NIE ZWIĘKSZAJ", "OGRANICZ RYZYKO"}:
            conditions.append(
                {
                    "ticker": ticker,
                    "condition": "jeżeli waga lub ryzyko nie spadnie",
                    "action": "nie zwiększaj pozycji",
                }
            )
        elif price > 0 and action == "TRZYMAJ / OBSERWUJ":
            conditions.append(
                {
                    "ticker": ticker,
                    "condition": "jeżeli pojawi się sygnał KUP 1–3",
                    "action": "przelicz plan kapitałowy",
                }
            )

        if len(conditions) >= 8:
            break

    return conditions


def build_daily_briefing(
    connection: sqlite3.Connection,
    available_cash: float,
) -> dict[str, Any]:
    intelligent = build_intelligent_portfolio(connection, available_cash)
    weekly = _weekly_performance(connection)
    market = _market_temperature(connection)
    events = event_center(connection, 0, 7, False)

    today_events = [event for event in events if event["days"] == 0]
    urgent_events = [event for event in events if 0 <= event["days"] <= 3]

    critical_actions = [
        row for row in intelligent["priorities"]
        if row["action"] in {
            "KUP W TRANSZACH",
            "USTAW LIMIT",
            "OGRANICZ RYZYKO",
            "ROZWAŻ REDUKCJĘ",
            "NIE ZWIĘKSZAJ",
            "POCZEKAJ NA WYDARZENIE",
            "UZUPEŁNIJ DANE",
        }
    ]

    if any(
        row["action"] in {"OGRANICZ RYZYKO", "ROZWAŻ REDUKCJĘ"}
        for row in critical_actions
    ):
        day_decision = "NAJPIERW OGRANICZ RYZYKO"
    elif any(row["action"] == "KUP W TRANSZACH" for row in critical_actions):
        day_decision = "SĄ WARUNKOWE OKAZJE"
    elif urgent_events:
        day_decision = "ZACHOWAJ OSTROŻNOŚĆ PRZED WYDARZENIAMI"
    else:
        day_decision = "BRAK PILNYCH DZIAŁAŃ"

    alerts = []
    for row in intelligent["priorities"]:
        if row["warnings"]:
            alerts.append(
                {
                    "ticker": row["ticker"],
                    "message": row["warnings"][0],
                    "severity": (
                        "WYSOKI"
                        if row["action"] in {
                            "OGRANICZ RYZYKO",
                            "ROZWAŻ REDUKCJĘ",
                        }
                        else "ŚREDNI"
                    ),
                }
            )
        if len(alerts) >= 10:
            break

    for event in urgent_events:
        alerts.append(
            {
                "ticker": event["ticker"],
                "message": (
                    f"{event['event_type']} "
                    f"{'dzisiaj' if event['days'] == 0 else f'za {event['days']} dni'}"
                ),
                "severity": "WYSOKI" if event["days"] <= 1 else "ŚREDNI",
            }
        )

    conditional = _conditional_plan(intelligent["priorities"])

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "day_decision": day_decision,
        "portfolio_value": intelligent["portfolio_value"],
        "portfolio_gain": intelligent["portfolio_gain"],
        "portfolio_score": intelligent["portfolio_score"],
        "confidence": intelligent["confidence"],
        "available_cash": intelligent["available_cash"],
        "reserve": intelligent["reserve"],
        "planned": intelligent["planned"],
        "market": market,
        "weekly": weekly,
        "today_events": today_events,
        "urgent_events": urgent_events,
        "priorities": intelligent["priorities"],
        "top_actions": critical_actions[:8],
        "conditional_plan": conditional,
        "alerts": alerts[:12],
        "source_plan": intelligent,
    }


def save_daily_briefing(
    connection: sqlite3.Connection,
    briefing: dict[str, Any],
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO daily_briefings(
            created_at,day_decision,portfolio_value_pln,portfolio_score,
            confidence,available_cash,reserve_pln,planned_pln,
            market_score,briefing_json
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (
            briefing["created_at"],
            briefing["day_decision"],
            briefing["portfolio_value"],
            briefing["portfolio_score"],
            briefing["confidence"],
            briefing["available_cash"],
            briefing["reserve"],
            briefing["planned"],
            briefing["market"]["score"],
            json.dumps(briefing, ensure_ascii=False),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def briefing_history(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT id,created_at,day_decision,portfolio_value_pln,
               portfolio_score,confidence,available_cash,
               reserve_pln,planned_pln,market_score
        FROM daily_briefings
        ORDER BY created_at DESC,id DESC
        LIMIT 100
        """
    ).fetchall()
