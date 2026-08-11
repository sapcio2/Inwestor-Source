from __future__ import annotations

from typing import Any

SEVERITY_RANK = {
    "CRITICAL": 4,
    "HIGH": 3,
    "WARNING": 2,
    "MEDIUM": 2,
    "INFO": 1,
    "LOW": 1,
}


def _text(value: Any) -> str:
    return str(value or "").strip()


def _upper(value: Any) -> str:
    return _text(value).upper()


def _int(value: Any, default: int = 0) -> int:
    try:
        return default if value is None else int(value)
    except (TypeError, ValueError):
        return default


def _severity(value: Any, default: str = "INFO") -> str:
    normalized = _upper(value)
    aliases = {
        "IMMEDIATE": "CRITICAL",
        "CRITICAL": "CRITICAL",
        "HIGH": "HIGH",
        "WARNING": "WARNING",
        "MEDIUM": "MEDIUM",
        "NORMAL": "INFO",
        "INFO": "INFO",
        "LOW": "LOW",
    }
    return aliases.get(normalized, default)


def _item(*, severity, category, title, reason, action, source,
          market="", ticker="", priority=0):
    return {
        "severity": _severity(severity),
        "category": _upper(category) or "GENERAL",
        "market": _upper(market),
        "ticker": _upper(ticker),
        "title": _text(title),
        "reason": _text(reason),
        "action": _text(action),
        "source": _upper(source),
        "priority": max(0, _int(priority)),
    }


def _portfolio_health_items(decision_center):
    health = decision_center.get("portfolio_health") or {}
    result = []

    for alert in health.get("alerts") or []:
        severity = _severity(alert.get("severity"), "MEDIUM")
        if SEVERITY_RANK.get(severity, 0) < SEVERITY_RANK["HIGH"]:
            continue
        result.append(_item(
            severity=severity,
            category="PORTFOLIO",
            ticker=alert.get("ticker"),
            title=alert.get("title") or "Alert portfela",
            reason=alert.get("message") or "Portfolio Health zgłosił alert.",
            action="Sprawdź wpływ alertu na portfel.",
            source="PORTFOLIO_HEALTH",
            priority=90 if severity == "CRITICAL" else 80,
        ))

    recommendations = sorted(
        list(health.get("recommendations") or []),
        key=lambda row: -_int(row.get("priority")),
    )
    for rec in recommendations[:3]:
        priority = _int(rec.get("priority"))
        if priority < 60:
            continue
        result.append(_item(
            severity="HIGH" if priority >= 80 else "WARNING",
            category="PORTFOLIO",
            ticker=rec.get("ticker"),
            title=rec.get("title") or "Rekomendacja portfela",
            reason=rec.get("reason"),
            action=rec.get("action") or "Sprawdź rekomendację portfela.",
            source="PORTFOLIO_HEALTH",
            priority=priority,
        ))
    return result


def _composite_queue_items(queue):
    """Return only Composite rows with a concrete attention trigger.

    V2 deliberately ignores plain ANALYZE_NOW. A high Composite score alone
    is not a reason to interrupt the user today.
    """
    result = []

    for row in queue.get("items") or []:
        queue_action = _upper(row.get("queue_action"))
        if queue_action != "REVIEW":
            continue

        ready = bool(row.get("decision_ready", True))
        data_quality_status = _upper(row.get("data_quality_status"))
        data_quality_reason = _text(row.get("data_quality_reason"))

        has_quality_trigger = (
            not ready
            or data_quality_status in {"INSUFFICIENT", "LOW", "WEAK", "BLOCKED"}
            or bool(data_quality_reason)
        )
        if not has_quality_trigger:
            continue

        reason = (
            data_quality_reason
            or _text(row.get("reason"))
            or "Decyzja wymaga przeglądu z powodu ograniczeń jakości danych."
        )

        result.append(_item(
            severity="WARNING",
            category="DATA",
            market=row.get("market"),
            ticker=row.get("ticker"),
            title="Dane wymagają weryfikacji",
            reason=reason,
            action="Uzupełnij lub zweryfikuj dane przed ponowną oceną decyzji.",
            source="COMPOSITE_ACTION_QUEUE",
            priority=64,
        ))

    return result


def _decision_item_attention(decision_center):
    result = []
    for row in decision_center.get("items") or []:
        market = row.get("market")
        ticker = row.get("ticker")
        recommendation = _upper(row.get("recommendation"))
        risk = _upper(row.get("risk"))

        if risk == "HIGH":
            result.append(_item(
                severity="HIGH",
                category="RISK",
                market=market,
                ticker=ticker,
                title="Wysokie ryzyko",
                reason=row.get("explanation") or "Decision Center oznaczył ryzyko jako wysokie.",
                action=row.get("next_action") or "Sprawdź ryzyko i założenia decyzji.",
                source="DECISION_CENTER",
                priority=82,
            ))
        elif recommendation == "SELL":
            result.append(_item(
                severity="WARNING",
                category="DECISION",
                market=market,
                ticker=ticker,
                title="Sygnał sprzedaży wymaga weryfikacji",
                reason=row.get("explanation") or "Decision Center zwraca rekomendację SELL.",
                action=row.get("next_action") or "Zweryfikuj pełną analizę przed decyzją.",
                source="DECISION_CENTER",
                priority=70,
            ))

        event_days = row.get("event_days")
        try:
            event_days_int = None if event_days is None else int(event_days)
        except (TypeError, ValueError):
            event_days_int = None

        if event_days_int is not None and 0 <= event_days_int <= 7:
            event_type = _text(row.get("event_type")) or "Wydarzenie"
            result.append(_item(
                severity="WARNING" if event_days_int <= 2 else "INFO",
                category="EVENT",
                market=market,
                ticker=ticker,
                title=f"{event_type}: {event_days_int} dni",
                reason=row.get("event_context") or f"{event_type} za {event_days_int} dni.",
                action="Sprawdź, czy wydarzenie zmienia założenia inwestycyjne.",
                source="DECISION_CENTER",
                priority=68 if event_days_int <= 2 else 45,
            ))
    return result


def _deduplicate(items):
    best = {}
    for row in items:
        key = (
            _upper(row.get("ticker")),
            _upper(row.get("category")),
            _text(row.get("title")).lower(),
        )
        current = best.get(key)
        if current is None:
            best[key] = row
            continue

        old_rank = (
            SEVERITY_RANK.get(_upper(current.get("severity")), 0),
            _int(current.get("priority")),
        )
        new_rank = (
            SEVERITY_RANK.get(_upper(row.get("severity")), 0),
            _int(row.get("priority")),
        )
        if new_rank > old_rank:
            best[key] = row
    return list(best.values())


def build_attention_brief(decision_center: dict[str, Any],
                          composite_queue: dict[str, Any],
                          *, limit: int = 5) -> dict[str, Any]:
    """Agreguje już policzone sygnały; nie odświeża danych i nie handluje."""
    items = [
        *_portfolio_health_items(decision_center),
        *_composite_queue_items(composite_queue),
        *_decision_item_attention(decision_center),
    ]
    items = _deduplicate(items)
    items.sort(key=lambda row: (
        -SEVERITY_RANK.get(_upper(row.get("severity")), 0),
        -_int(row.get("priority")),
        _upper(row.get("ticker")),
        _text(row.get("title")),
    ))

    bounded_limit = max(1, min(_int(limit, 5), 10))
    visible = items[:bounded_limit]

    checked_symbols = {
        _upper(row.get("ticker"))
        for row in decision_center.get("items") or []
        if _upper(row.get("ticker"))
    }
    attention_symbols = {
        _upper(row.get("ticker"))
        for row in visible
        if _upper(row.get("ticker"))
    }

    critical_count = sum(
        1 for row in visible if _upper(row.get("severity")) == "CRITICAL"
    )
    high_count = sum(
        1 for row in visible if _upper(row.get("severity")) == "HIGH"
    )

    if critical_count:
        status = "CRITICAL"
        message = f"{len(visible)} spraw wymaga uwagi; {critical_count} ma priorytet krytyczny."
    elif visible:
        status = "ATTENTION"
        message = (
            "Jedna sprawa wymaga uwagi."
            if len(visible) == 1
            else f"{len(visible)} spraw wymaga uwagi."
        )
    else:
        status = "OK"
        message = "Brak istotnych spraw wymagających uwagi."

    return {
        "status": status,
        "message": message,
        "attention_count": len(visible),
        "critical_count": critical_count,
        "high_count": high_count,
        "checked_count": len(checked_symbols),
        "quiet_count": max(0, len(checked_symbols) - len(attention_symbols)),
        "items": visible,
        "limit": bounded_limit,
        "automatic_trading": False,
    }


__all__ = ["build_attention_brief"]
