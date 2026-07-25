from __future__ import annotations

from app.decision.analytics_engine import analyze_portfolio


def build_decision_center(connection):
    return analyze_portfolio(connection)
