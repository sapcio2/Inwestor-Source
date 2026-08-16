from __future__ import annotations

from typing import Any

from app.backend.decision_snapshot import compare_decision_snapshots
from app.backend.decision_snapshot_history import decision_snapshot_history
from app.backend.decision_recheck_history import decision_recheck_history


def _table_exists(connection, name: str) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",(name,)).fetchone() is not None

def _owned_ids(connection, table: str, id_column: str, user_id: int) -> set[int]:
    if not _table_exists(connection,table): return set()
    return {int(r[0]) for r in connection.execute(f"SELECT {id_column} FROM {table} WHERE user_id=?",(int(user_id),)).fetchall()}

def build_decision_history_timeline(connection, *, market: str, ticker: str, limit: int = 20, user_id: int | None = None) -> dict[str, Any]:
    """Return persisted decision snapshots as a readable newest-first timeline."""
    safe_limit=max(1,min(100,int(limit or 20)))
    rows=decision_snapshot_history(connection,market=market,ticker=ticker,limit=200 if user_id is not None else safe_limit+1)
    if user_id is not None and _table_exists(connection,'decision_snapshot_history_owners'):
        allowed=_owned_ids(connection,'decision_snapshot_history_owners','snapshot_id',int(user_id))
        rows=[r for r in rows if int(r.get('id') or 0) in allowed]
    rows=rows[:safe_limit+1]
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
        "rechecks": decision_recheck_history(
            connection,
            market=market_norm,
            ticker=ticker_norm,
            limit=safe_limit,
        ) if user_id is None else _scoped_rechecks(
            connection,
            market=market_norm,
            ticker=ticker_norm,
            limit=safe_limit,
            user_id=user_id,
        ),
    }

def _scoped_rechecks(connection, *, market: str, ticker: str, limit: int, user_id: int | None):
    rows=decision_recheck_history(connection,market=market,ticker=ticker,limit=200 if user_id is not None else limit)
    if user_id is None or not _table_exists(connection,'decision_recheck_history_owners'):
        return rows[:limit]
    allowed=_owned_ids(connection,'decision_recheck_history_owners','recheck_id',int(user_id))
    return [r for r in rows if int(r.get('id') or 0) in allowed][:limit]


__all__ = ["build_decision_history_timeline"]
