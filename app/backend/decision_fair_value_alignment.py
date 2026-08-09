from __future__ import annotations

from typing import Any, Mapping


def apply_fair_value_alignment(
    confidence: Mapping[str, Any],
    *,
    valuation_signal: str,
    valuation_confidence_pct: float | None,
    priority_action: str,
) -> dict[str, Any]:
    """Expose Fair Value alignment and conservatively calibrate final trust.

    This layer never changes the final action.  It only makes an explicit,
    high-confidence contradiction visible and prevents Decision Confidence
    from overstating certainty.
    """
    result = dict(confidence)
    signal = str(valuation_signal or "UNKNOWN").upper()
    action = str(priority_action or "").upper()
    try:
        fv_confidence = max(0.0, min(100.0, float(valuation_confidence_pct or 0.0)))
    except (TypeError, ValueError):
        fv_confidence = 0.0

    alignment = "NEUTRAL"
    if signal == "UNDERVALUED":
        alignment = "SUPPORTS" if action in {"TOP_PICK", "WATCH"} else "CONFLICTS"
    elif signal == "OVERVALUED":
        alignment = "SUPPORTS" if action in {"WAIT", "AVOID"} else "CONFLICTS"

    if alignment == "CONFLICTS" and fv_confidence >= 65.0:
        score = min(float(result.get("decision_confidence_score") or 0.0), 68.0)
        result["decision_confidence_score"] = round(score, 1)
        factors = list(result.get("decision_confidence_limiting_factors") or [])
        factor = "Fair Value jest sprzeczne z końcowym kierunkiem decyzji"
        if factor not in factors:
            factors.append(factor)
        result["decision_confidence_limiting_factors"] = factors
        if score < 40:
            level, label = "VERY_LOW", "BARDZO NISKIE"
        elif score < 55:
            level, label = "LOW", "NISKIE"
        elif score < 70:
            level, label = "MEDIUM", "ŚREDNIE"
        elif score < 85:
            level, label = "HIGH", "WYSOKIE"
        else:
            level, label = "VERY_HIGH", "BARDZO WYSOKIE"
        result["decision_confidence_level"] = level
        result["decision_confidence_label"] = label
        result["decision_confidence_summary"] = (
            "Wiarygodność decyzji jest ograniczona przez istotną sprzeczność z Fair Value."
        )

    result["decision_confidence_valuation_alignment"] = alignment
    result["decision_confidence_valuation_signal"] = signal
    return result


__all__ = ["apply_fair_value_alignment"]
