from __future__ import annotations

from typing import Any


def build_decision_monitoring(
    *,
    decision_ready: bool,
    decision_confidence_score: float,
    evidence_quality: str,
    valuation_alignment: str,
    final_quality_status: str,
    actionability_status: str,
    upgrade_triggers: list[str] | tuple[str, ...] = (),
    downgrade_triggers: list[str] | tuple[str, ...] = (),
    watch_for: list[str] | tuple[str, ...] = (),
    hard_financial_risk: bool = False,
) -> dict[str, Any]:
    """Describe when the current decision should be reviewed again.

    RC1.8.1o is descriptive only: it does not schedule jobs, persist state,
    refresh data, change the decision, or create orders.
    """
    confidence = max(0.0, min(100.0, float(decision_confidence_score or 0.0)))
    evidence = str(evidence_quality or "INSUFFICIENT").strip().upper()
    alignment = str(valuation_alignment or "NEUTRAL").strip().upper()
    quality = str(final_quality_status or "CAUTION").strip().upper()
    actionability = str(actionability_status or "WAIT_FOR_TRIGGER").strip().upper()

    triggers: list[dict[str, str]] = []

    def add(kind: str, severity: str, label: str) -> None:
        text = str(label or "").strip()
        if text and not any(x["label"] == text for x in triggers):
            triggers.append({"kind": kind, "severity": severity, "label": text})

    if hard_financial_risk or quality == "BLOCKED":
        add("RISK", "CRITICAL", "Zmiana lub usunięcie twardej flagi ryzyka wymaga ponownej oceny decyzji.")
    if not decision_ready:
        add("DATA", "HIGH", "Uzupełnienie danych do decision_ready = true wymaga ponownej oceny.")
    if evidence in {"INSUFFICIENT", "LOW", "WEAK"}:
        add("EVIDENCE", "HIGH", "Zmiana jakości evidence wymaga ponownego przeliczenia decyzji.")
    else:
        add("EVIDENCE", "MEDIUM", "Istotne pogorszenie jakości evidence wymaga ponownej oceny.")
    if confidence < 60:
        add("CONFIDENCE", "HIGH", "Przekroczenie przez Decision Confidence progu 60/100 wymaga ponownej oceny.")
    else:
        add("CONFIDENCE", "MEDIUM", "Spadek Decision Confidence poniżej 60/100 wymaga ponownej oceny.")
    if alignment == "CONFLICTS":
        add("FAIR_VALUE", "HIGH", "Usunięcie konfliktu Fair Value z decyzją wymaga ponownej oceny.")
    else:
        add("FAIR_VALUE", "MEDIUM", "Zmiana Fair Value na sygnał sprzeczny z decyzją wymaga ponownej oceny.")
    if quality in {"CONFLICTED", "CAUTION"}:
        add("QUALITY", "HIGH", "Zmiana Final Decision Quality wymaga ponownej oceny decyzji.")

    for text in list(upgrade_triggers or ())[:2]:
        add("UPGRADE", "MEDIUM", str(text))
    for text in list(downgrade_triggers or ())[:2]:
        add("DOWNGRADE", "HIGH", str(text))
    for text in list(watch_for or ())[:2]:
        add("WATCH", "LOW", str(text))

    critical = sum(1 for x in triggers if x["severity"] == "CRITICAL")
    high = sum(1 for x in triggers if x["severity"] == "HIGH")
    if critical:
        status = "REVIEW_REQUIRED"
        urgency = "IMMEDIATE"
    elif high >= 2 or actionability in {"DATA_OR_RISK_BLOCK", "REVIEW_CONFLICT"}:
        status = "MONITOR_CLOSELY"
        urgency = "HIGH"
    else:
        status = "MONITOR"
        urgency = "NORMAL"

    summary = (
        f"Monitoring decyzji: {status}. Zdefiniowano {len(triggers)} triggerów zmiany; "
        f"priorytet ponownej oceny: {urgency}."
    )
    return {
        "decision_monitoring_status": status,
        "decision_monitoring_urgency": urgency,
        "decision_monitoring_summary": summary,
        "decision_change_triggers": triggers,
        "decision_recheck_required": bool(critical),
    }


__all__ = ["build_decision_monitoring"]
