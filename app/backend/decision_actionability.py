from __future__ import annotations

from typing import Any


def _clean(items: list[Any] | tuple[Any, ...], limit: int = 3) -> list[str]:
    out: list[str] = []
    for item in items or ():
        if isinstance(item, dict):
            text = str(
                item.get("action")
                or item.get("reason")
                or item.get("label")
                or item.get("title")
                or ""
            ).strip()
        else:
            text = str(item or "").strip()
        if text and text not in out:
            out.append(text)
        if len(out) >= limit:
            break
    return out


def _append_unique(target: list[str], text: str, limit: int = 3) -> None:
    text = str(text or "").strip()
    if text and text not in target and len(target) < limit:
        target.append(text)


def build_decision_actionability(
    *,
    priority_action: str,
    decision_ready: bool,
    decision_confidence_score: float,
    evidence_quality: str,
    valuation_alignment: str,
    valuation_potential_pct: float | None,
    final_quality_status: str,
    final_quality_recommendation: str,
    limiting_factors: list[str] | tuple[str, ...] = (),
    missing_evidence: list[Any] | tuple[Any, ...] = (),
    contradictions: list[str] | tuple[str, ...] = (),
    risk_flags: list[str] | tuple[str, ...] = (),
    follow_up: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    """Translate the existing decision into a practical, non-trading next step.

    RC1.8.1n is advisory only. It never changes priority_action, queue_action,
    rating, scores, portfolio state or order state.
    """
    action = str(priority_action or "WAIT").strip().upper()
    quality = str(final_quality_status or "CAUTION").strip().upper()
    evidence = str(evidence_quality or "INSUFFICIENT").strip().upper()
    alignment = str(valuation_alignment or "NEUTRAL").strip().upper()
    confidence = max(0.0, min(100.0, float(decision_confidence_score or 0.0)))

    if not decision_ready or quality == "BLOCKED":
        status = "DATA_OR_RISK_BLOCK"
        next_action = "Nie podejmuj nowej transakcji. Najpierw usuń blokadę danych lub twardego ryzyka."
    elif quality == "CONFLICTED":
        status = "REVIEW_CONFLICT"
        next_action = "Wstrzymaj decyzję transakcyjną i wyjaśnij sprzeczne sygnały przed zmianą ekspozycji."
    elif action == "TOP_PICK":
        status = "ACTIONABLE" if confidence >= 75 and quality == "CONSISTENT" else "ACTIONABLE_WITH_CAUTION"
        next_action = "Przygotuj ręczny plan wejścia i limity ryzyka; przed zleceniem potwierdź kurs oraz aktualność danych."
    elif action == "WATCH":
        status = "WATCH_FOR_TRIGGER"
        next_action = "Pozostaw spółkę na watchliście i czekaj na potwierdzenie warunków poprawiających decyzję."
    elif action == "AVOID":
        status = "AVOID_NEW_EXPOSURE"
        next_action = "Nie zwiększaj ekspozycji. Wróć do analizy dopiero po materialnej poprawie danych lub profilu ryzyka."
    else:
        status = "WAIT_FOR_TRIGGER"
        next_action = "Wstrzymaj nowe wejście i czekaj na sygnał, który poprawi jakość lub spójność decyzji."

    watch_for: list[str] = []
    for source in (missing_evidence, follow_up, contradictions, risk_flags, limiting_factors):
        for text in _clean(source, 3):
            _append_unique(watch_for, text, 4)
    if not watch_for:
        watch_for = ["Aktualność wyników, Fair Value, kursu i kluczowych ryzyk przed kolejną decyzją."]

    upgrade: list[str] = []
    if not decision_ready:
        _append_unique(upgrade, "Uzupełnienie brakujących danych tak, aby decision_ready = true.")
    if evidence in {"INSUFFICIENT", "LOW", "WEAK"}:
        _append_unique(upgrade, "Poprawa jakości evidence co najmniej do poziomu MEDIUM.")
    if confidence < 75:
        _append_unique(upgrade, "Wzrost Decision Confidence do co najmniej 75/100.")
    if alignment == "CONFLICTS":
        _append_unique(upgrade, "Usunięcie konfliktu Fair Value z kierunkiem końcowej decyzji.")
    if quality in {"BLOCKED", "CONFLICTED", "CAUTION"}:
        _append_unique(upgrade, "Poprawa Final Decision Quality do statusu CONSISTENT.")
    if action in {"WATCH", "WAIT"} and valuation_potential_pct is not None and float(valuation_potential_pct) <= 0:
        _append_unique(upgrade, "Pojawienie się dodatniego i wiarygodnego potencjału względem Fair Value.")
    if not upgrade:
        _append_unique(upgrade, "Utrzymanie wysokiego confidence i spójnych sygnałów przy kolejnej aktualizacji danych.")

    downgrade: list[str] = []
    _append_unique(downgrade, "Pojawienie się nowej twardej flagi ryzyka lub statusu BLOCKED.")
    if confidence >= 60:
        _append_unique(downgrade, "Spadek Decision Confidence poniżej 60/100.")
    if alignment != "CONFLICTS":
        _append_unique(downgrade, "Zmiana Fair Value na sygnał sprzeczny z kierunkiem decyzji.")
    if evidence not in {"INSUFFICIENT", "LOW", "WEAK"}:
        _append_unique(downgrade, "Pogorszenie jakości evidence lub utrata kluczowych danych.")

    recommendation = str(final_quality_recommendation or "").strip()
    summary = f"Status wykonawczy: {status}. {next_action}"
    if recommendation and recommendation not in summary:
        summary = f"{summary} Kontrola jakości: {recommendation}"

    return {
        "decision_actionability_status": status,
        "decision_actionability_summary": summary,
        "decision_next_action": next_action,
        "decision_watch_for": watch_for,
        "decision_upgrade_triggers": upgrade,
        "decision_downgrade_triggers": downgrade,
        "decision_actionability_action": action,
    }


__all__ = ["build_decision_actionability"]
