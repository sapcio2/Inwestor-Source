from __future__ import annotations

from typing import Any

from app.backend.decision_snapshot import compare_decision_snapshots
from app.backend.decision_snapshot_history import decision_snapshot_history
from app.backend.decision_recheck_history import decision_recheck_history


def build_decision_history_timeline(connection, *, market: str, ticker: str, limit: int = 20) -> dict[str, Any]:
    """Return persisted decision snapshots as a readable newest-first timeline."""
    safe_limit = max(1, min(100, int(limit or 20)))
    # Read one extra row so the oldest returned item can still be compared with
    # the immediately preceding persisted state when available.
    rows = decision_snapshot_history(connection, market=market, ticker=ticker, limit=safe_limit + 1)
    items: list[dict[str, Any]] = []
    visible = rows[:safe_limit]
    for index, row in enumerate(visible):
        previous_row = rows[index + 1] if index + 1 < len(rows) else None
        current = row["snapshot"]
        comparison = compare_decision_snapshots(previous_row["snapshot"] if previous_row else None, current)
        items.append({
            "id": row["id"],
            "created_at": row["created_at"],
            "fingerprint": row["fingerprint"],
            "priority_action": current.get("priority_action", "WAIT"),
            "decision_confidence_score": current.get("decision_confidence_score", 0.0),
            "evidence_quality": current.get("evidence_quality", "INSUFFICIENT"),
            "valuation_alignment": current.get("valuation_alignment", "NEUTRAL"),
            "final_quality_status": current.get("final_quality_status", "CAUTION"),
            "monitoring_status": current.get("monitoring_status", "MONITOR"),
            "monitoring_urgency": current.get("monitoring_urgency", "NORMAL"),
            "decision_ready": bool(current.get("decision_ready", False)),
            "hard_financial_risk": bool(current.get("hard_financial_risk", False)),
            "change_status": comparison["decision_change_status"],
            "change_summary": comparison["decision_change_summary"],
            "changes": comparison["decision_changes"],
        })
    market_norm = str(market or "").strip().upper()
    ticker_norm = str(ticker or "").strip().upper()
    return {
        "market": market_norm,
        "ticker": ticker_norm,
        "count": len(items),
        "has_history": bool(items),
        "items": items,
        "rechecks": decision_recheck_history(connection, market=market_norm, ticker=ticker_norm, limit=safe_limit),
    }


__all__ = ["build_decision_history_timeline"]
