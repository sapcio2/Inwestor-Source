from __future__ import annotations

from typing import Any


def _num(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def calculate_decision_confidence(
    *,
    coverage_pct: float,
    confidence_pct: float,
    data_quality_status: str,
    decision_ready: bool,
    conviction_agreement_pct: float,
    valuation_confidence_pct: float | None,
    valuation_available: bool,
    hard_financial_risk: bool = False,
    evidence_quality: str = "",
) -> dict[str, Any]:
    """Calibrate trust in the final decision without changing the decision itself."""

    coverage = _clamp(_num(coverage_pct) or 0.0)
    source_confidence = _clamp(_num(confidence_pct) or 0.0)
    agreement = _clamp(_num(conviction_agreement_pct) or 0.0)

    if valuation_available:
        valuation_confidence = _clamp(_num(valuation_confidence_pct) or 0.0)
        valuation_completeness = 100.0
    else:
        valuation_confidence = 50.0
        valuation_completeness = 50.0

    raw = (
        coverage * 0.30
        + source_confidence * 0.30
        + agreement * 0.20
        + valuation_confidence * 0.15
        + valuation_completeness * 0.05
    )

    quality = str(data_quality_status or "").upper()
    evidence = str(evidence_quality or "").upper()
    caps = [100.0]

    if quality == "INSUFFICIENT":
        caps.append(35.0)
    elif quality == "LOW":
        caps.append(50.0)
    elif quality == "MEDIUM":
        caps.append(78.0)

    if not decision_ready:
        caps.append(50.0)

    # RC1.8.1k — Evidence quality is an independent trust gate.  Composite
    # coverage can be high while the actual pillar evidence remains weak.
    if evidence == "INSUFFICIENT":
        caps.append(40.0)
    elif evidence == "LOW":
        caps.append(55.0)
    elif evidence == "MEDIUM":
        caps.append(80.0)

    # Hard financial risk does not make the AVOID decision unreliable by itself.
    # It is reported as context, while confidence still describes evidence quality.
    decision_confidence_score = round(min(raw, min(caps)), 1)

    if decision_confidence_score >= 85:
        level, label = "VERY_HIGH", "BARDZO WYSOKIE"
    elif decision_confidence_score >= 70:
        level, label = "HIGH", "WYSOKIE"
    elif decision_confidence_score >= 55:
        level, label = "MEDIUM", "ŚREDNIE"
    elif decision_confidence_score >= 40:
        level, label = "LOW", "NISKIE"
    else:
        level, label = "VERY_LOW", "BARDZO NISKIE"

    limiting_factors: list[str] = []
    if quality == "INSUFFICIENT":
        limiting_factors.append("niewystarczająca jakość danych")
    elif quality == "LOW":
        limiting_factors.append("niska jakość danych")
    elif quality == "MEDIUM":
        limiting_factors.append("umiarkowana jakość danych")

    if coverage < 90:
        limiting_factors.append("niepełne pokrycie danych")
    if source_confidence < 70:
        limiting_factors.append("obniżone confidence źródeł")
    if agreement < 65:
        limiting_factors.append("ograniczona zgodność filarów")
    if not valuation_available:
        limiting_factors.append("brak pełnego kontekstu Fair Value")
    elif valuation_confidence < 65:
        limiting_factors.append("niskie confidence Fair Value")
    if not decision_ready:
        limiting_factors.append("wynik nie jest jeszcze decision-ready")
    if evidence in {"INSUFFICIENT", "LOW", "MEDIUM"}:
        limiting_factors.append(f"jakość evidence: {evidence.lower()}")

    if decision_confidence_score >= 85:
        summary = "Końcowa decyzja jest bardzo dobrze potwierdzona przez dostępne dane."
    elif decision_confidence_score >= 70:
        summary = "Końcowa decyzja ma dobre potwierdzenie w dostępnych danych."
    elif decision_confidence_score >= 55:
        summary = "Decyzja jest użyteczna, ale wymaga umiarkowanej ostrożności interpretacyjnej."
    elif decision_confidence_score >= 40:
        summary = "Wiarygodność decyzji jest ograniczona i wymaga dodatkowej weryfikacji."
    else:
        summary = "Dane są zbyt słabe, aby traktować końcową decyzję jako stabilną."

    return {
        "decision_confidence_score": decision_confidence_score,
        "decision_confidence_level": level,
        "decision_confidence_label": label,
        "decision_confidence_summary": summary,
        "decision_confidence_limiting_factors": limiting_factors,
        "decision_confidence_raw_score": round(raw, 1),
        "decision_confidence_cap": round(min(caps), 1),
        "decision_confidence_inputs": {
            "coverage_pct": coverage,
            "confidence_pct": source_confidence,
            "agreement_pct": agreement,
            "valuation_confidence_pct": valuation_confidence,
            "valuation_available": bool(valuation_available),
            "data_quality_status": quality,
            "decision_ready": bool(decision_ready),
            "hard_financial_risk": bool(hard_financial_risk),
            "evidence_quality": evidence,
        },
    }
