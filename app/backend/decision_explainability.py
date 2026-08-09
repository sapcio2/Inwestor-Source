from __future__ import annotations

from typing import Any


def _clean(items: list[Any] | tuple[Any, ...], limit: int = 3) -> list[str]:
    out: list[str] = []
    for item in items or ():
        if isinstance(item, dict):
            text = str(item.get("reason") or item.get("label") or item.get("title") or "").strip()
        else:
            text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
        if len(out) >= limit:
            break
    return out


def build_decision_explanation(
    *,
    priority_action: str,
    priority_label: str,
    decision_summary: str,
    decision_confidence_score: float,
    decision_confidence_label: str,
    evidence_quality: str,
    valuation_alignment: str,
    valuation_summary: str,
    final_quality_status: str,
    final_quality_summary: str,
    positive_evidence: list[Any] | tuple[Any, ...] = (),
    negative_evidence: list[Any] | tuple[Any, ...] = (),
    contradictions: list[str] | tuple[str, ...] = (),
    risk_flags: list[str] | tuple[str, ...] = (),
    strengths: list[str] | tuple[str, ...] = (),
    weaknesses: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    """Create a concise, deterministic 'why this decision?' view.

    RC1.8.1m is explanatory only: it consumes existing decision outputs and
    never changes priority_action, queue_action, scores or trading behaviour.
    """
    action = str(priority_action or "").strip().upper()
    label = str(priority_label or action or "DECYZJA").strip()
    confidence = max(0.0, min(100.0, float(decision_confidence_score or 0.0)))

    pros = _clean(positive_evidence, 2)
    for text in _clean(strengths, 2):
        if text not in pros:
            pros.append(text)
        if len(pros) >= 3:
            break

    risks = _clean(contradictions, 2)
    for source in (risk_flags, negative_evidence, weaknesses):
        for text in _clean(source, 2):
            if text not in risks:
                risks.append(text)
            if len(risks) >= 3:
                break
        if len(risks) >= 3:
            break

    if not pros:
        pros = [str(decision_summary or "Brak jednoznacznego argumentu wspierającego decyzję.").strip()]
    if not risks:
        risks = ["Brak krytycznego konfliktu w dostępnych sygnałach; nadal obowiązuje standardowa kontrola ryzyka."]

    fv = str(valuation_summary or "Brak pełnej wyceny Fair Value.").strip()
    alignment = str(valuation_alignment or "NEUTRAL").strip().upper()
    fv_line = f"{fv} Zgodność Fair Value z decyzją: {alignment}."

    confidence_line = (
        f"Decision Confidence: {confidence:.1f}/100 ({decision_confidence_label or '—'}); "
        f"jakość evidence: {str(evidence_quality or 'INSUFFICIENT').upper()}."
    )
    quality_line = str(final_quality_summary or "Brak dodatkowej oceny spójności.").strip()

    headline = f"Dlaczego {label}?"
    summary = f"{decision_summary} {confidence_line} {quality_line}".strip()

    return {
        "decision_explanation_headline": headline,
        "decision_explanation_summary": summary,
        "decision_explanation_pros": pros,
        "decision_explanation_risks": risks,
        "decision_explanation_fair_value": fv_line,
        "decision_explanation_confidence": confidence_line,
        "decision_explanation_quality_status": str(final_quality_status or "CAUTION").upper(),
        "decision_explanation_action": action,
    }


__all__ = ["build_decision_explanation"]
