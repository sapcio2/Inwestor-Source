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


def _component_scores(composite: dict[str, Any]) -> list[float]:
    scores: list[float] = []
    for item in composite.get("components") or []:
        if not item.get("available", False):
            continue
        score = _num(item.get("normalized_score"))
        if score is not None:
            scores.append(_clamp(score))
    return scores


def _agreement_score(composite: dict[str, Any]) -> float:
    scores = _component_scores(composite)
    if len(scores) < 2:
        return 50.0
    spread = max(scores) - min(scores)
    return round(_clamp(100.0 - spread * 1.5), 1)


def _valuation_support(potential_pct: float | None) -> float:
    if potential_pct is None:
        return 50.0
    return round(_clamp(50.0 + float(potential_pct)), 1)


def calculate_decision_conviction(
    composite: dict[str, Any],
    *,
    priority_action: str,
    queue_action: str,
    data_quality_status: str,
    decision_ready: bool,
    valuation_potential_pct: float | None = None,
    hard_financial_risk: bool = False,
) -> dict[str, Any]:
    score = _clamp(_num(composite.get("score")) or 0.0)
    coverage = _clamp(_num(composite.get("coverage_pct")) or 0.0)
    confidence = _clamp(_num(composite.get("confidence_pct")) or 0.0)
    agreement = _agreement_score(composite)
    valuation = _valuation_support(valuation_potential_pct)

    raw = (
        score * 0.40
        + confidence * 0.20
        + coverage * 0.15
        + agreement * 0.15
        + valuation * 0.10
    )

    priority = str(priority_action or "").upper()
    queue = str(queue_action or "").upper()
    quality = str(data_quality_status or "").upper()

    caps = [100.0, {
        "TOP_PICK": 100.0,
        "WATCH": 75.0,
        "WAIT": 45.0,
        "AVOID": 25.0,
    }.get(priority, 50.0)]

    if queue == "SKIP":
        caps.append(25.0)
    elif queue == "MONITOR":
        caps.append(45.0)
    elif queue == "REVIEW":
        caps.append(75.0)

    if quality == "INSUFFICIENT":
        caps.append(30.0)
    elif quality == "LOW":
        caps.append(45.0)
    elif quality == "MEDIUM":
        caps.append(75.0)

    if not decision_ready:
        caps.append(45.0)
    if hard_financial_risk:
        caps.append(20.0)

    conviction_score = round(min(raw, min(caps)), 1)

    if conviction_score >= 80:
        level, label = "VERY_HIGH", "BARDZO WYSOKIE"
    elif conviction_score >= 65:
        level, label = "HIGH", "WYSOKIE"
    elif conviction_score >= 50:
        level, label = "MEDIUM", "ŚREDNIE"
    elif conviction_score >= 35:
        level, label = "LOW", "NISKIE"
    else:
        level, label = "VERY_LOW", "BARDZO NISKIE"

    limiting_factors: list[str] = []
    if quality in {"INSUFFICIENT", "LOW"}:
        limiting_factors.append("jakość danych")
    if not decision_ready:
        limiting_factors.append("wynik nie jest jeszcze decision-ready")
    if priority == "WAIT":
        limiting_factors.append("końcowy priorytet WAIT")
    if priority == "AVOID":
        limiting_factors.append("końcowy priorytet AVOID")
    if hard_financial_risk:
        limiting_factors.append("krytyczna kondycja finansowa")
    if agreement < 55:
        limiting_factors.append("duża rozbieżność między filarami")
    if valuation_potential_pct is None:
        limiting_factors.append("brak pełnego kontekstu wyceny")

    if priority == "TOP_PICK" and conviction_score >= 80:
        summary = "Bardzo mocna i spójna okazja według dostępnych danych."
    elif priority in {"TOP_PICK", "WATCH"} and conviction_score >= 65:
        summary = "Mocna okazja, ale nadal wymaga standardowej weryfikacji przed decyzją."
    elif priority in {"TOP_PICK", "WATCH"}:
        summary = "Sygnał jest dodatni, lecz siłę okazji ogranicza jakość lub spójność danych."
    elif priority == "WAIT":
        summary = "Potencjał nie jest obecnie wystarczająco potwierdzony do podniesienia priorytetu."
    elif priority == "AVOID":
        summary = "Siła okazji jest niska; nadrzędny profil ryzyka pozostaje negatywny."
    else:
        summary = "Siła okazji wymaga dalszej weryfikacji."

    return {
        "conviction_score": conviction_score,
        "conviction_level": level,
        "conviction_label": label,
        "conviction_summary": summary,
        "conviction_agreement_pct": agreement,
        "conviction_valuation_support": valuation,
        "conviction_limiting_factors": limiting_factors,
        "conviction_raw_score": round(raw, 1),
        "conviction_cap": round(min(caps), 1),
    }
