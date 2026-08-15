from __future__ import annotations

import sqlite3
from collections import Counter
from typing import Any

from app.backend.financial_health_explainability import financial_health_explainability
from app.portfolio.positions import valued_positions


RATINGS = ("EXCELLENT", "GOOD", "WATCH", "RISK", "DISTRESS", "INCOMPLETE")
SEVERITY_ORDER = {"INFO": 0, "WARNING": 1, "HIGH": 2, "CRITICAL": 3}


def _position_universe(connection: sqlite3.Connection, user_id=None) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for row in valued_positions(connection, user_id=user_id):
        market = str(row["market"] or "").strip().upper()
        ticker = str(row["ticker"] or "").strip().upper()
        if not market or not ticker:
            continue
        key = (market, ticker)
        item = grouped.setdefault(
            key,
            {
                "market": market,
                "ticker": ticker,
                "name": str(row["name"] or ticker),
                "value_pln": 0.0,
            },
        )
        item["value_pln"] += float(row["value_pln"] or 0.0)
    return list(grouped.values())


def portfolio_financial_health(
    connection: sqlite3.Connection,
    user_id=None,
) -> dict[str, Any]:
    positions = _position_universe(connection, user_id=user_id)
    total_value = sum(float(item["value_pln"]) for item in positions)

    ranking: list[dict[str, Any]] = []
    unavailable: list[dict[str, Any]] = []
    risk_flags: list[dict[str, Any]] = []
    weighted_score_sum = 0.0
    scored_value = 0.0

    for position in positions:
        try:
            health = financial_health_explainability(
                connection,
                market=position["market"],
                ticker=position["ticker"],
            )
        except Exception as exc:
            unavailable.append({
                **position,
                "reason": str(exc),
            })
            continue

        score = health.get("score")
        rating = str(health.get("rating") or "INCOMPLETE").upper()
        confidence = float(health.get("confidence_pct") or 0.0)
        value_pln = float(position["value_pln"])
        weight_pct = (value_pln / total_value * 100.0) if total_value > 0 else 0.0

        item = {
            **position,
            "portfolio_weight_pct": round(weight_pct, 2),
            "score": float(score) if score is not None else None,
            "rating": rating if rating in RATINGS else "INCOMPLETE",
            "confidence_pct": round(confidence, 1),
            "highest_severity": str(health.get("highest_severity") or "INFO"),
            "risk_flag_count": int(health.get("risk_flag_count") or 0),
            "summary": str(health.get("summary") or ""),
        }
        ranking.append(item)

        if score is not None:
            weighted_score_sum += float(score) * value_pln
            scored_value += value_pln

        for flag in health.get("risk_flags") or []:
            risk_flags.append({
                "market": position["market"],
                "ticker": position["ticker"],
                "name": position["name"],
                "portfolio_weight_pct": round(weight_pct, 2),
                "code": str(flag.get("code") or ""),
                "severity": str(flag.get("severity") or "INFO"),
                "title": str(flag.get("title") or ""),
                "explanation": str(flag.get("explanation") or ""),
                "source": str(flag.get("source") or ""),
            })

    ranking.sort(
        key=lambda item: (
            item["score"] is None,
            -(item["score"] or -1.0),
            -item["portfolio_weight_pct"],
            item["ticker"],
        )
    )

    risk_flags.sort(
        key=lambda item: (
            -SEVERITY_ORDER.get(item["severity"], 0),
            -float(item["portfolio_weight_pct"]),
            item["ticker"],
            item["code"],
        )
    )

    rating_counts = Counter(item["rating"] for item in ranking)
    distribution = {rating: int(rating_counts.get(rating, 0)) for rating in RATINGS}
    avg_score = (
        round(weighted_score_sum / scored_value, 1)
        if scored_value > 0
        else None
    )
    coverage_pct = (
        round(scored_value / total_value * 100.0, 1)
        if total_value > 0
        else 0.0
    )

    return {
        "portfolio_value_pln": round(total_value, 2),
        "position_count": len(positions),
        "scored_position_count": sum(1 for item in ranking if item["score"] is not None),
        "unavailable_position_count": len(unavailable),
        "weighted_average_score": avg_score,
        "coverage_pct": coverage_pct,
        "distribution": distribution,
        "ranking": ranking,
        "top_risk_flags": risk_flags[:20],
        "risk_flag_count": len(risk_flags),
        "unavailable": unavailable,
    }
