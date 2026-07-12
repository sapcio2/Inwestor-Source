from __future__ import annotations

from app.decision.analytics_engine import (
    analyze_portfolio,
    analyze_position,
    save_snapshot,
    snapshot_history,
)


def build_decision_center(connection):
    return analyze_portfolio(connection)
