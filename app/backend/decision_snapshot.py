from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping


def build_decision_snapshot(*, priority_action: str, decision_confidence_score: float,
                            evidence_quality: str, valuation_alignment: str,
                            final_quality_status: str, monitoring_status: str,
                            monitoring_urgency: str, decision_ready: bool,
                            hard_financial_risk: bool = False) -> dict[str, Any]:
    """Build a stable, persistence-free snapshot of the final decision state."""
    state = {
        "priority_action": str(priority_action or "WAIT").strip().upper(),
        "decision_confidence_score": round(max(0.0, min(100.0, float(decision_confidence_score or 0.0))), 1),
        "evidence_quality": str(evidence_quality or "INSUFFICIENT").strip().upper(),
        "valuation_alignment": str(valuation_alignment or "NEUTRAL").strip().upper(),
        "final_quality_status": str(final_quality_status or "CAUTION").strip().upper(),
        "monitoring_status": str(monitoring_status or "MONITOR").strip().upper(),
        "monitoring_urgency": str(monitoring_urgency or "NORMAL").strip().upper(),
        "decision_ready": bool(decision_ready),
        "hard_financial_risk": bool(hard_financial_risk),
    }
    raw = json.dumps(state, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    fingerprint = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return {"decision_snapshot_version": 1, "decision_snapshot_fingerprint": fingerprint, **state}


def compare_decision_snapshots(previous: Mapping[str, Any] | None,
                               current: Mapping[str, Any]) -> dict[str, Any]:
    """Compare two snapshots without guessing a previous state when none exists."""
    if not previous:
        return {
            "decision_change_status": "NO_BASELINE",
            "decision_change_summary": "Brak poprzedniego snapshotu decyzji do porównania.",
            "decision_changed": False,
            "decision_changes": [],
        }

    changes: list[dict[str, Any]] = []
    fields = (
        ("priority_action", "Decyzja"),
        ("decision_confidence_score", "Decision Confidence"),
        ("evidence_quality", "Evidence Quality"),
        ("valuation_alignment", "Fair Value Alignment"),
        ("final_quality_status", "Final Decision Quality"),
        ("monitoring_status", "Monitoring"),
        ("monitoring_urgency", "Monitoring urgency"),
        ("decision_ready", "Decision Ready"),
        ("hard_financial_risk", "Hard Financial Risk"),
    )
    for key, label in fields:
        before, after = previous.get(key), current.get(key)
        if before != after:
            changes.append({"field": key, "label": label, "before": before, "after": after})

    changed = bool(changes)
    return {
        "decision_change_status": "CHANGED" if changed else "UNCHANGED",
        "decision_change_summary": (
            f"Wykryto {len(changes)} zmian od poprzedniego snapshotu decyzji."
            if changed else "Brak zmian względem poprzedniego snapshotu decyzji."
        ),
        "decision_changed": changed,
        "decision_changes": changes,
    }


__all__ = ["build_decision_snapshot", "compare_decision_snapshots"]
