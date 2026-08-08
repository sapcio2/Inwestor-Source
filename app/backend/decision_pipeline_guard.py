from __future__ import annotations

from typing import Any

from app.backend.composite_data_quality import composite_data_quality


QUEUE_ACTIONS = {
    "TOP_PICK": "ANALYZE_NOW",
    "WATCH": "REVIEW",
    "WAIT": "MONITOR",
    "AVOID": "SKIP",
}


def _num(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def apply_decision_pipeline_guard(
    row: dict[str, Any],
    *,
    priority_action: str,
    queue_action: str | None = None,
    explicit_data_quality: bool = True,
    preserve_existing_avoid: bool = True,
) -> dict[str, Any]:
    quality = composite_data_quality(row)
    priority = str(priority_action or "AVOID").upper()
    queue = str(queue_action or QUEUE_ACTIONS.get(priority, "SKIP")).upper()

    health = _num(row.get("financial_health_score"))
    hard_financial_risk = health is not None and health < 35.0

    guard_applied = False
    guard_reason = ""

    if priority == "AVOID" and preserve_existing_avoid:
        # Downstream (Decision Details / Action Queue) zachowuje już podjęte AVOID.
        priority = "AVOID"
        queue = "SKIP"
        if hard_financial_risk:
            guard_applied = True
            guard_reason = (
                "Krytycznie słaba kondycja finansowa ma pierwszeństwo przed "
                "ograniczeniami jakości danych."
            )
    elif hard_financial_risk:
        priority = "AVOID"
        queue = "SKIP"
        guard_applied = True
        guard_reason = (
            "Krytycznie słaba kondycja finansowa ma pierwszeństwo przed "
            "ograniczeniami jakości danych."
        )
    elif explicit_data_quality and quality["data_quality_status"] == "INSUFFICIENT":
        priority = "WAIT"
        queue = "MONITOR"
        guard_applied = True
        guard_reason = quality["data_quality_reason"]
    elif explicit_data_quality and quality["data_quality_status"] == "LOW":
        if queue == "ANALYZE_NOW":
            queue = "REVIEW"
            guard_applied = True
            guard_reason = quality["data_quality_reason"]

    return {
        **quality,
        "priority_action": priority,
        "queue_action": queue,
        "hard_financial_risk": hard_financial_risk,
        "guard_applied": guard_applied,
        "guard_reason": guard_reason,
    }
