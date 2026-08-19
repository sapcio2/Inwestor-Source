from __future__ import annotations

from typing import Any

from app.services.historical_scenario_engine import analyze_historical_scenario
from app.services.historical_scenario_interpreter import interpret_historical_scenario

DEFAULT_HORIZON_MONTHS = 12

def build_historical_decision_context(
    connection,
    *,
    market: str,
    ticker: str,
    horizon_months: int = DEFAULT_HORIZON_MONTHS,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    base = {
        "status": "UNAVAILABLE",
        "market": market,
        "ticker": ticker,
        "horizon_months": int(horizon_months),
        "informational_only": True,
        "affects_decision": False,
        "affects_confidence": False,
        "affects_evidence_quality": False,
        "title": "Kontekst historyczny",
        "notice": (
            "Kontekst historyczny ma charakter informacyjny i nie wpływa na "
            "aktualną decyzję, Decision Confidence ani Evidence Quality."
        ),
    }
    if not ticker:
        return {**base, "reason": "Brak tickera do analizy historycznej."}
    try:
        scenario = analyze_historical_scenario(
            connection,
            market=market,
            ticker=ticker,
            horizon_months=int(horizon_months),
            quantity=1.0,
        )
        interpretation = interpret_historical_scenario(scenario)
    except Exception as exc:
        return {**base, "reason": str(exc)}
    if interpretation.get("status") != "OK":
        return {
            **base,
            "status": "INSUFFICIENT_HISTORY",
            "history_from": scenario.get("history_from") or "",
            "history_to": scenario.get("history_to") or "",
            "window_count": int(scenario.get("window_count") or 0),
            "reason": scenario.get("reason") or interpretation.get("summary") or "Brak wystarczającej historii.",
        }
    rs = scenario.get("return_stats") or {}
    ds = scenario.get("drawdown_stats") or {}
    return {
        **base,
        "status": "OK",
        "history_from": scenario.get("history_from") or "",
        "history_to": scenario.get("history_to") or "",
        "window_count": int(scenario.get("window_count") or 0),
        "potential_level": interpretation.get("potential_level") or "",
        "potential_label": interpretation.get("potential_label") or "",
        "risk_level": interpretation.get("risk_level") or "",
        "risk_label": interpretation.get("risk_label") or "",
        "repeatability_level": interpretation.get("repeatability_level") or "",
        "repeatability_label": interpretation.get("repeatability_label") or "",
        "profile": interpretation.get("profile") or "",
        "headline": interpretation.get("headline") or "",
        "summary": interpretation.get("summary") or "",
        "median_pct": rs.get("median_pct"),
        "p10_pct": rs.get("p10_pct"),
        "p90_pct": rs.get("p90_pct"),
        "positive_windows_pct": rs.get("positive_windows_pct"),
        "worst_pct": rs.get("worst_pct"),
        "worst_drawdown_pct": ds.get("worst_max_drawdown_pct"),
        "cautions": list(interpretation.get("cautions") or []),
        "disclaimer": interpretation.get("disclaimer") or "",
    }
