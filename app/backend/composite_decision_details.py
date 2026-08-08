from __future__ import annotations

from typing import Any

from app.backend.composite_data_quality import composite_data_quality
from app.backend.decision_pipeline_guard import apply_decision_pipeline_guard


def _num(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _component_map(composite: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for item in composite.get("components") or []:
        name = str(item.get("name") or "").upper()
        if name:
            result[name] = item
    return result


def _strengths_and_weaknesses(
    components: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    weaknesses: list[str] = []

    labels = {
        "VALUATION": "Wycena",
        "FINANCIAL_HEALTH": "Kondycja finansowa",
        "GROWTH": "Wzrost",
        "QUALITY": "Jakość",
    }

    for key in ("VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY"):
        item = components.get(key) or {}
        score = _num(item.get("normalized_score"))
        if score is None:
            continue
        label = labels[key]
        if score >= 65:
            strengths.append(f"{label}: mocny filar ({score:.1f}/100).")
        elif score < 45:
            weaknesses.append(f"{label}: słaby filar ({score:.1f}/100).")

    return strengths, weaknesses


def build_composite_decision_details(
    composite: dict[str, Any],
    *,
    priority_action: str,
    priority_reason: str,
    queue_action: str,
) -> dict[str, Any]:
    components = _component_map(composite)
    strengths, weaknesses = _strengths_and_weaknesses(components)

    coverage = _num(composite.get("coverage_pct")) or 0.0
    confidence = _num(composite.get("confidence_pct")) or 0.0
    health_score = _num((components.get("FINANCIAL_HEALTH") or {}).get("normalized_score"))
    guard_input = {
        "coverage_pct": coverage,
        "confidence_pct": confidence,
        "financial_health_score": health_score,
    }
    guarded = apply_decision_pipeline_guard(
        guard_input,
        priority_action=str(priority_action or ""),
        queue_action=str(queue_action or ""),
        explicit_data_quality=True,
    )
    data_quality = {
        "data_quality_status": guarded["data_quality_status"],
        "data_quality_label": guarded["data_quality_label"],
        "data_quality_reason": guarded["data_quality_reason"],
        "decision_ready": guarded["decision_ready"],
    }
    guarded_priority_action = guarded["priority_action"]
    guarded_queue_action = guarded["queue_action"]

    action_labels = {
        "TOP_PICK": "TOP PICK",
        "WATCH": "OBSERWUJ",
        "WAIT": "POCZEKAJ",
        "AVOID": "UNIKAJ",
    }
    queue_labels = {
        "ANALYZE_NOW": "ANALIZUJ TERAZ",
        "REVIEW": "PRZEJRZYJ",
        "MONITOR": "MONITORUJ",
        "SKIP": "POMIŃ",
    }
    final_reason = str(priority_reason or "")
    if guarded.get("guard_applied") and guarded.get("guard_reason"):
        final_reason = str(guarded["guard_reason"])

    decision_summary = {
        "TOP_PICK": "Mocny kandydat do dalszej analizy inwestycyjnej.",
        "WATCH": "Kandydat do obserwacji i dalszej analizy.",
        "WAIT": "Na obecnych danych lepiej poczekać na mocniejszy sygnał.",
        "AVOID": "Profil ryzyka nie uzasadnia obecnie dalszego priorytetu.",
    }.get(guarded_priority_action, "Wymagana dalsza analiza.")

    if guarded.get("hard_financial_risk"):
        risk_summary = "Krytycznie słaba kondycja finansowa jest głównym czynnikiem ryzyka."
    elif weaknesses:
        risk_summary = "Najważniejsze ryzyka: " + " ".join(weaknesses[:2])
    elif not data_quality["decision_ready"]:
        risk_summary = data_quality["data_quality_reason"]
    else:
        risk_summary = "Brak krytycznego sygnału ryzyka w dostępnych filarach Composite Rating."

    next_step = {
        "ANALYZE_NOW": "Przejdź do pełnej analizy spółki przed decyzją inwestycyjną.",
        "REVIEW": "Zweryfikuj słabsze filary i źródła danych przed podjęciem decyzji.",
        "MONITOR": "Monitoruj spółkę i uzupełnij dane przed ponowną oceną.",
        "SKIP": "Nie zwiększaj priorytetu bez wyraźnej poprawy profilu ryzyka lub danych.",
    }.get(guarded_queue_action, "Zweryfikuj dane przed podjęciem decyzji.")

    follow_up: list[str] = []
    if not data_quality["decision_ready"]:
        follow_up.append(data_quality["data_quality_reason"])
    if guarded.get("hard_financial_risk"):
        follow_up.append("Krytyczna kondycja finansowa wymaga analizy ryzyka przed jakąkolwiek decyzją.")
    if coverage < 100:
        follow_up.append("Uzupełnij brakujące dane, aby zwiększyć pokrycie Composite Rating.")
    if confidence < 75:
        follow_up.append("Zweryfikuj źródła danych i czynniki obniżające confidence.")
    if not strengths:
        follow_up.append("Brak wyraźnego mocnego filaru — wymagana dodatkowa analiza jakościowa.")
    if weaknesses:
        follow_up.append("Przeanalizuj słabe filary przed podjęciem decyzji inwestycyjnej.")

    diagnostics = composite.get("diagnostics") or []
    for item in diagnostics:
        if not item.get("available", True):
            action = str(item.get("action") or "").strip()
            if action and action not in follow_up:
                follow_up.append(action)

    return {
        "market": str(composite.get("market") or "").upper(),
        "ticker": str(composite.get("ticker") or "").upper(),
        "score": _num(composite.get("score")),
        "rating": str(composite.get("rating") or "INCOMPLETE"),
        "coverage_pct": coverage,
        "confidence_pct": confidence,
        "data_quality_status": data_quality["data_quality_status"],
        "data_quality_label": data_quality["data_quality_label"],
        "data_quality_reason": data_quality["data_quality_reason"],
        "decision_ready": data_quality["decision_ready"],
        "available_components": int(composite.get("available_components") or 0),
        "total_components": int(composite.get("total_components") or 4),
        "priority_action": guarded_priority_action,
        "priority_label": action_labels.get(guarded_priority_action, guarded_priority_action),
        "priority_reason": final_reason,
        "queue_action": guarded_queue_action,
        "queue_label": queue_labels.get(guarded_queue_action, guarded_queue_action),
        "decision_summary": decision_summary,
        "decision_reason": final_reason,
        "risk_summary": risk_summary,
        "next_step": next_step,
        "components": [
            {
                "name": key,
                "score": _num((components.get(key) or {}).get("normalized_score")),
                "confidence_pct": _num((components.get(key) or {}).get("confidence_pct")),
                "available": bool((components.get(key) or {}).get("available", False)),
            }
            for key in ("VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY")
        ],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "follow_up": follow_up,
        "diagnostics": diagnostics,
        "automatic_trading": False,
    }
