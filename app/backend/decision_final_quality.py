from __future__ import annotations

from typing import Any


def _norm(value: Any) -> str:
    return str(value or "").strip().upper()


def evaluate_final_decision_quality(
    *,
    priority_action: str,
    decision_confidence_score: float,
    evidence_quality: str,
    valuation_alignment: str,
    valuation_confidence_pct: float | None,
    decision_ready: bool,
    hard_financial_risk: bool,
    weaknesses: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    """Build one explicit quality/consistency view of the final decision.

    RC1.8.1l deliberately does *not* modify TOP_PICK/WATCH/WAIT/AVOID and does
    not introduce another investment rating.  It only explains whether the
    already-produced final decision is internally consistent and which risks
    or contradictions should limit the user's trust in it.
    """
    action = _norm(priority_action)
    evidence = _norm(evidence_quality) or "INSUFFICIENT"
    alignment = _norm(valuation_alignment) or "NEUTRAL"
    confidence = max(0.0, min(100.0, float(decision_confidence_score or 0.0)))
    try:
        fv_confidence = max(0.0, min(100.0, float(valuation_confidence_pct or 0.0)))
    except (TypeError, ValueError):
        fv_confidence = 0.0

    contradictions: list[str] = []
    risk_flags: list[str] = []

    if hard_financial_risk:
        risk_flags.append("Krytyczna kondycja finansowa")
        if action in {"TOP_PICK", "WATCH"}:
            contradictions.append("Pozytywny kierunek decyzji koliduje z krytycznym ryzykiem finansowym")

    if alignment == "CONFLICTS" and fv_confidence >= 65.0:
        contradictions.append("Fair Value o wysokiej wiarygodności jest sprzeczne z kierunkiem decyzji")

    if evidence in {"LOW", "INSUFFICIENT"}:
        risk_flags.append(f"Ograniczona jakość evidence: {evidence}")
        if confidence >= 70.0:
            contradictions.append("Wysoka deklarowana wiarygodność decyzji nie jest wsparta jakością evidence")

    if not decision_ready:
        risk_flags.append("Dane nie spełniają warunku decision-ready")

    weak_count = len(tuple(weaknesses or ()))
    if weak_count >= 2:
        risk_flags.append("Co najmniej dwa słabe filary Composite Rating")
    elif weak_count == 1:
        risk_flags.append("Jeden słaby filar Composite Rating")

    if confidence < 55.0:
        risk_flags.append("Niska wiarygodność końcowej decyzji")

    # Keep ordering stable and avoid duplicate UI messages.
    contradictions = list(dict.fromkeys(contradictions))
    risk_flags = list(dict.fromkeys(risk_flags))

    if hard_financial_risk:
        status = "BLOCKED"
        label = "KRYTYCZNA OSTROŻNOŚĆ"
        summary = "Końcowa decyzja wymaga krytycznej ostrożności z powodu twardego ryzyka finansowego."
    elif contradictions:
        status = "CONFLICTED"
        label = "SPRZECZNA"
        summary = "Końcowa decyzja zawiera istotne sprzeczności, które wymagają ręcznej weryfikacji."
    elif not decision_ready or evidence in {"LOW", "INSUFFICIENT"} or confidence < 55.0 or weak_count >= 2:
        status = "CAUTION"
        label = "OSTROŻNOŚĆ"
        summary = "Kierunek decyzji jest spójny, ale jakość danych lub profil ryzyka ograniczają jej pewność."
    else:
        status = "CONSISTENT"
        label = "SPÓJNA"
        summary = "Confidence, evidence, Fair Value i dostępne sygnały ryzyka są spójne z końcowym kierunkiem decyzji."

    if status == "BLOCKED":
        recommendation = "Najpierw przeanalizuj twarde ryzyko finansowe; nie zwiększaj priorytetu wyłącznie na podstawie ratingu."
    elif status == "CONFLICTED":
        recommendation = "Wyjaśnij wskazane sprzeczności przed potraktowaniem decyzji jako wiarygodnego sygnału."
    elif status == "CAUTION":
        recommendation = "Uzupełnij dane i zweryfikuj czynniki ryzyka przed zwiększeniem przekonania do decyzji."
    else:
        recommendation = "Decyzja jest wewnętrznie spójna; przejdź do standardowej analizy inwestycyjnej i kontroli ryzyka."

    return {
        "final_decision_quality_status": status,
        "final_decision_quality_label": label,
        "final_decision_quality_summary": summary,
        "final_decision_contradictions": contradictions,
        "final_decision_risk_flags": risk_flags,
        "final_decision_quality_recommendation": recommendation,
    }


__all__ = ["evaluate_final_decision_quality"]
