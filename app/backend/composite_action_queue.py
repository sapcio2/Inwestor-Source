from __future__ import annotations

from typing import Any


QUEUE_ACTIONS = {
    "TOP_PICK": ("ANALYZE_NOW", 1),
    "WATCH": ("REVIEW", 2),
    "WAIT": ("MONITOR", 3),
    "AVOID": ("SKIP", 4),
}


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return default if value is None else float(value)
    except (TypeError, ValueError):
        return default


def build_composite_action_queue(
    priority_payload: dict[str, Any],
    *,
    limit: int = 15,
    include_avoid: bool = False,
) -> dict[str, Any]:
    """Translate Composite Rating priorities into a Decision Center work queue.

    This is an analysis queue only. It never creates, modifies or executes orders.
    """
    rows: list[dict[str, Any]] = []

    for item in priority_payload.get("items") or []:
        priority = str(item.get("priority_action") or "AVOID").upper()
        queue_action, queue_rank = QUEUE_ACTIONS.get(priority, ("SKIP", 4))

        has_data_quality = "data_quality_status" in item
        data_quality_status = (
            str(item.get("data_quality_status") or "INSUFFICIENT").upper()
            if has_data_quality
            else ""
        )
        data_quality_label = str(item.get("data_quality_label") or "")
        data_quality_reason = str(item.get("data_quality_reason") or "")
        decision_ready = bool(item.get("decision_ready", False)) if has_data_quality else True

        # RC1.8.0q FIX2:
        # Guard działa tylko dla nowych payloadów, które jawnie niosą
        # data_quality_status. Starsze payloady zachowują historyczne
        # mapowanie TOP_PICK/WATCH/WAIT/AVOID.
        if has_data_quality and priority != "AVOID":
            if data_quality_status == "INSUFFICIENT":
                queue_action, queue_rank = "MONITOR", 3
            elif data_quality_status == "LOW" and queue_action == "ANALYZE_NOW":
                queue_action, queue_rank = "REVIEW", 2

        if queue_action == "SKIP" and not include_avoid:
            continue

        rows.append({
            "market": str(item.get("market") or "").upper(),
            "ticker": str(item.get("ticker") or "").upper(),
            "name": str(item.get("name") or ""),
            "priority_action": priority,
            "queue_action": queue_action,
            "queue_rank": queue_rank,
            "score": item.get("score"),
            "coverage_pct": _num(item.get("coverage_pct")),
            "confidence_pct": _num(item.get("confidence_pct")),
            "data_quality_status": data_quality_status,
            "data_quality_label": data_quality_label,
            "data_quality_reason": data_quality_reason,
            "decision_ready": decision_ready,
            "financial_health_score": item.get("financial_health_score"),
            "growth_score": item.get("growth_score"),
            "quality_score": item.get("quality_score"),
            "reason": str(item.get("priority_reason") or ""),
        })

    rows.sort(
        key=lambda row: (
            row["queue_rank"],
            -_num(row.get("score"), -1.0),
            -_num(row.get("confidence_pct")),
            -_num(row.get("coverage_pct")),
            row["market"],
            row["ticker"],
        )
    )

    bounded_limit = max(1, min(int(limit or 15), 100))
    rows = rows[:bounded_limit]

    counts = {
        "ANALYZE_NOW": 0,
        "REVIEW": 0,
        "MONITOR": 0,
        "SKIP": 0,
    }
    for row in rows:
        counts[row["queue_action"]] += 1

    return {
        "items": rows,
        "count": len(rows),
        "source_count": int(priority_payload.get("count") or 0),
        "source_universe_count": int(priority_payload.get("universe_count") or 0),
        "error_count": int(priority_payload.get("error_count") or 0),
        "counts": counts,
        "limit": bounded_limit,
        "include_avoid": bool(include_avoid),
        "automatic_trading": False,
    }
