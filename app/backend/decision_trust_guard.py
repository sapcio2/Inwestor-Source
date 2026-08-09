from __future__ import annotations

from typing import Any


def evaluate_decision_trust_guard(
    *,
    freshness_status: Any,
    freshness_summary: Any = "",
    freshness_recheck_required: bool = False,
) -> dict[str, Any]:
    """Translate data freshness into an explicit action-trust guard.

    The guard never changes the analytical decision itself.  It only says
    whether that decision is sufficiently current to be acted upon.
    """
    status = str(freshness_status or "PARTIAL").strip().upper()
    summary = str(freshness_summary or "").strip()

    if freshness_recheck_required or status == "STALE":
        trust_status = "RECHECK_REQUIRED"
        label = "ODŚWIEŻ DANE PRZED OCENĄ"
        trusted_for_action = False
        action = "REFRESH_BEFORE_ACTION"
        reasons = ["Co najmniej jedno kluczowe źródło danych jest nieaktualne."]
        if summary:
            reasons.append(summary)
        guard_summary = "Decyzja pozostaje widoczna, ale jej aktualność wymaga ponownego potwierdzenia po odświeżeniu danych."
    elif status == "PARTIAL":
        trust_status = "LIMITED"
        label = "WYMAGA WERYFIKACJI"
        trusted_for_action = False
        action = "VERIFY_MISSING_TIMESTAMPS"
        reasons = ["Nie można potwierdzić wieku wszystkich kluczowych źródeł danych."]
        if summary:
            reasons.append(summary)
        guard_summary = "Nie można jeszcze w pełni potwierdzić aktualności decyzji; zweryfikuj brakujące znaczniki czasu."
    elif status == "AGING":
        trust_status = "CAUTION"
        label = "AKTUALNA Z OSTROŻNOŚCIĄ"
        trusted_for_action = True
        action = "REFRESH_WHEN_PRACTICAL"
        reasons = ["Dane są jeszcze użyteczne, ale zbliżają się do granicy świeżości."]
        if summary:
            reasons.append(summary)
        guard_summary = "Decyzja pozostaje aktualna, ale część źródeł zbliża się do granicy świeżości i warto je odświeżyć."
    else:
        trust_status = "TRUSTED"
        label = "DECYZJA AKTUALNA"
        trusted_for_action = True
        action = "NO_FRESHNESS_BLOCK"
        reasons = []
        guard_summary = "Świeżość danych pozwala ufać bieżącej decyzji bez dodatkowej weryfikacji recency."

    return {
        "decision_trust_status": trust_status,
        "decision_trust_label": label,
        "decision_trust_summary": guard_summary,
        "decision_trusted_for_action": trusted_for_action,
        "decision_trust_action": action,
        "decision_trust_reasons": reasons,
    }
