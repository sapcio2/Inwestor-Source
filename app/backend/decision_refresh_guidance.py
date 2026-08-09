from __future__ import annotations

from typing import Any


_ACTIONS = {
    "MARKET": ("REFRESH_MARKET_DATA", "Odśwież notowanie"),
    "FUNDAMENTALS": ("REFRESH_FUNDAMENTALS", "Zaktualizuj fundamenty"),
    "FAIR_VALUE": ("RECALCULATE_FAIR_VALUE", "Przelicz Fair Value"),
}


def build_decision_refresh_guidance(
    *,
    freshness_sources: Any,
    trust_status: Any,
) -> dict[str, Any]:
    """Build concrete refresh/recheck guidance from freshness diagnostics.

    The guidance is advisory only: it does not mutate the analytical decision.
    """
    sources = freshness_sources if isinstance(freshness_sources, list) else []
    normalized_trust = str(trust_status or "LIMITED").strip().upper()

    actions: list[dict[str, str]] = []
    seen: set[str] = set()
    statuses: list[str] = []

    for source in sources:
        if not isinstance(source, dict):
            continue
        kind = str(source.get("kind") or "").strip().upper()
        status = str(source.get("status") or "UNKNOWN").strip().upper()
        statuses.append(status)
        if status == "FRESH" or kind not in _ACTIONS:
            continue
        code, label = _ACTIONS[kind]
        if code in seen:
            continue
        seen.add(code)
        reason = {
            "STALE": "Źródło jest nieaktualne.",
            "AGING": "Źródło zbliża się do granicy świeżości.",
            "UNKNOWN": "Nie można potwierdzić wieku źródła.",
        }.get(status, "Źródło wymaga ponownej weryfikacji.")
        actions.append({"code": code, "label": label, "source": kind, "reason": reason})

    if normalized_trust == "RECHECK_REQUIRED" or "STALE" in statuses:
        status = "REFRESH_REQUIRED"
        label = "ODŚWIEŻ PRZED PONOWNĄ OCENĄ"
        summary = "Odśwież wskazane źródła, a następnie ponownie przelicz decyzję przed działaniem."
    elif normalized_trust == "LIMITED" or "UNKNOWN" in statuses:
        status = "VERIFY_REQUIRED"
        label = "ZWERYFIKUJ DANE"
        summary = "Potwierdź lub odśwież źródła bez wiarygodnego znacznika czasu, a potem ponownie oceń decyzję."
    elif normalized_trust == "CAUTION" or "AGING" in statuses:
        status = "REFRESH_RECOMMENDED"
        label = "ODŚWIEŻENIE ZALECANE"
        summary = "Dane są jeszcze użyteczne, ale odświeżenie wskazanych źródeł zwiększy wiarygodność decyzji."
    else:
        status = "READY"
        label = "BRAK POTRZEBY ODŚWIEŻENIA"
        summary = "Kluczowe źródła są wystarczająco świeże; dodatkowe odświeżenie nie jest wymagane."

    return {
        "decision_refresh_status": status,
        "decision_refresh_label": label,
        "decision_refresh_summary": summary,
        "decision_refresh_actions": actions,
        "decision_refresh_recheck_after_updates": bool(actions),
    }
