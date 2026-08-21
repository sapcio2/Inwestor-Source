from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable


def _read(value: Any, *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(value, dict) and name in value:
            return value[name]
        if hasattr(value, name):
            return getattr(value, name)
    return default


def _items(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, Iterable) and not isinstance(
        value,
        (str, bytes, dict),
    ):
        return list(value)
    return []


def _float(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


def _int(value: Any) -> int:
    try:
        return int(round(float(value or 0)))
    except (TypeError, ValueError):
        return 0


def _text(value: Any) -> str:
    return str(value or "").strip()


def _strings(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return [
        text
        for item in _items(value)
        if (text := _text(item))
    ]


def _recommendation(item: Any) -> str:
    explicit = _text(
        _read(
            item,
            "recommendation",
            "decision",
            "signal",
            "level",
            default="",
        )
    ).upper()

    aliases = {
        "KUP": "BUY",
        "BUY": "BUY",
        "STRONG_BUY": "BUY",
        "DOKUP": "BUY",
        "TRZYMAJ": "HOLD",
        "HOLD": "HOLD",
        "WAIT": "HOLD",
        "CZEKAJ": "HOLD",
        "WATCH": "HOLD",
        "SPRZEDAJ": "SELL",
        "SELL": "SELL",
        "REDUCE": "SELL",
        "REDUKUJ": "SELL",
    }
    if explicit in aliases:
        return aliases[explicit]

    buy_strength = _float(_read(item, "buy_strength", default=0))
    sell_strength = _float(_read(item, "sell_strength", default=0))
    score = _float(_read(item, "score", default=50))

    if buy_strength >= max(70, sell_strength + 15) or score >= 75:
        return "BUY"
    if sell_strength >= max(70, buy_strength + 15) or score < 35:
        return "SELL"
    return "HOLD"


def _investment_action(item: Any) -> str:
    explicit = _text(
        _read(
            item,
            "investment_action",
            "recommendation",
            "decision",
            "signal",
            "level",
            default="",
        )
    ).upper()
    aliases = {
        "KUP": "BUY",
        "BUY": "BUY",
        "STRONG_BUY": "BUY",
        "DOKUP": "BUY",
        "TRZYMAJ": "HOLD",
        "HOLD": "HOLD",
        "WAIT": "HOLD",
        "CZEKAJ": "HOLD",
        "WATCH": "HOLD",
        "REDUCE": "REDUCE",
        "REDUKUJ": "REDUCE",
        "ROZWAŻ REDUKCJĘ": "REDUCE",
        "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ": "REDUCE",
        "SPRZEDAJ": "SELL",
        "SELL": "SELL",
    }
    if explicit in aliases:
        return aliases[explicit]
    return _recommendation(item)


def _hard_financial_risk_guard(item: Any) -> dict[str, Any]:
    hard_risk = bool(_read(item, "hard_financial_risk", default=False))
    priority_action = _text(_read(item, "priority_action", default="")).upper()
    blocked = hard_risk or priority_action == "AVOID"
    return {
        "blocked": blocked,
        "hard_financial_risk": hard_risk,
        "priority_action": priority_action,
        "reason": (
            "Twarde ryzyko finansowe / Composite AVOID wymaga przeglądu "
            "i blokuje zwiększanie ekspozycji." if blocked else ""
        ),
    }


def _apply_hard_financial_risk_guard(
    *,
    recommendation: str,
    investment_action: str,
    risk: str,
    final_guidance: str,
    guard: dict[str, Any],
) -> dict[str, str]:
    if not guard.get("blocked"):
        return {
            "recommendation": recommendation,
            "investment_action": investment_action,
            "risk": risk,
            "final_guidance": final_guidance,
        }

    safe_recommendation = recommendation
    safe_action = investment_action
    safe_guidance = final_guidance

    if recommendation == "BUY":
        safe_recommendation = "HOLD"
    if investment_action == "BUY":
        safe_action = "HOLD"
    if recommendation == "BUY" or investment_action == "BUY":
        safe_guidance = "NIE DOKUPUJ — WYMAGANA ANALIZA RYZYKA FINANSOWEGO"

    safe_risk = risk
    if risk in ("LOW", "UNKNOWN", ""):
        safe_risk = "HIGH"

    return {
        "recommendation": safe_recommendation,
        "investment_action": safe_action,
        "risk": safe_risk,
        "final_guidance": safe_guidance,
    }

def _portfolio_policy(item: Any) -> dict[str, Any]:
    current_weight = _optional_float(
        _read(
            item,
            "current_weight_pct",
            "position_weight_pct",
            "weight_pct",
            default=None,
        )
    )
    max_weight = _optional_float(
        _read(
            item,
            "max_weight_pct",
            "max_position_pct",
            default=None,
        )
    )

    if (
        current_weight is None
        or max_weight is None
        or current_weight < 0
        or max_weight <= 0
    ):
        return {
            "portfolio_constraint": "UNKNOWN",
            "portfolio_action": "UNKNOWN",
            "current_weight_pct": current_weight,
            "max_weight_pct": max_weight,
            "portfolio_constraint_reason": "Brak kompletnych danych o wadze pozycji i limicie.",
        }

    if current_weight > max_weight:
        return {
            "portfolio_constraint": "OVERWEIGHT",
            "portfolio_action": "NO_ADD",
            "current_weight_pct": current_weight,
            "max_weight_pct": max_weight,
            "portfolio_constraint_reason": (
                f"Udział pozycji {current_weight:.1f}% przekracza limit {max_weight:.1f}%. "
                "To blokuje dalsze zwiększanie, ale samo w sobie nie jest sygnałem sprzedaży."
            ),
        }

    return {
        "portfolio_constraint": "OK",
        "portfolio_action": "ALLOW",
        "current_weight_pct": current_weight,
        "max_weight_pct": max_weight,
        "portfolio_constraint_reason": (
            f"Udział pozycji {current_weight:.1f}% mieści się w limicie {max_weight:.1f}%."
        ),
    }


def _event_context(item: Any) -> dict[str, Any]:
    days = _optional_int(_read(item, "event_days", default=None))
    event_type = _text(_read(item, "event_type", default=""))
    if days is None:
        return {"event_days": None, "event_type": event_type, "event_context": ""}
    if days == 0:
        when = "dzisiaj"
    elif days == 1:
        when = "jutro"
    elif days > 1:
        when = f"za {days} dni"
    else:
        when = f"{abs(days)} dni temu"
    label = event_type or "wydarzenie"
    return {
        "event_days": days,
        "event_type": event_type,
        "event_context": f"{label} {when}",
    }


def _final_guidance(investment_action: str, portfolio_action: str) -> str:
    action = str(investment_action or "HOLD").upper()
    sizing = str(portfolio_action or "UNKNOWN").upper()

    if action == "SELL":
        return "SPRZEDAJ"
    if action == "REDUCE":
        return "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ"
    if sizing == "NO_ADD":
        if action == "BUY":
            return "NIE DOKUPUJ — POZYCJA PONAD LIMITEM"
        return "TRZYMAJ — NIE DOKUPUJ"
    if action == "BUY":
        return "KUP / DOKUPUJ ZGODNIE Z PLANEM"
    return "TRZYMAJ / OBSERWUJ"


def _risk(value: Any) -> str:
    risk = _text(value).upper()
    aliases = {
        "LOW": "LOW",
        "NISKIE": "LOW",
        "MEDIUM": "MEDIUM",
        "MODERATE": "MEDIUM",
        "ŚREDNIE": "MEDIUM",
        "HIGH": "HIGH",
        "WYSOKIE": "HIGH",
    }
    return aliases.get(risk, "UNKNOWN")


def _decision_sources(snapshot: Any) -> list[Any]:
    prepared = _items(
        _read(snapshot, "decision_items", default=None)
    )
    if prepared:
        return prepared

    direct = _items(_read(snapshot, "decisions", default=None))
    if direct:
        return direct

    ranking = _read(snapshot, "ranking", default=None)
    insights = _items(_read(ranking, "insights", "items", default=None))
    if insights:
        return insights

    recommendation = _read(snapshot, "recommendation", default=None)
    candidates = _items(
        _read(
            recommendation,
            "decisions",
            "items",
            "ranking",
            default=None,
        )
    )
    return candidates


def _priority(snapshot: Any) -> dict[str, Any]:
    recommendation = _read(snapshot, "recommendation", default={})
    ranking = _read(snapshot, "ranking", default={})

    # Zgodność ze starszym formatem, w którym pełny kontekst
    # priorytetu był zagnieżdżony w recommendation.portfolio_context
    # albo recommendation.priority.
    priority = _read(
        recommendation,
        "portfolio_context",
        "priority",
        default=None,
    )

    # Aktualny DailyRecommendation przechowuje kontekst priorytetu
    # w płaskich polach focus_* oraz priority_type. Odczytujemy je
    # przed awaryjnym użyciem tekstowego ranking.priority, aby ticker,
    # uzasadnienie, działanie i pewność pochodziły z jednego źródła.
    modern_priority = {
        "priority_type": _read(
            recommendation,
            "priority_type",
            default="GENERAL",
        ),
        "ticker": _read(
            recommendation,
            "focus_ticker",
            default="",
        ),
        "reason": _read(
            recommendation,
            "focus_reason",
            default="",
        ),
        "warning": _read(
            recommendation,
            "focus_warning",
            default="",
        ),
        "action": _read(
            recommendation,
            "focus_action",
            default="",
        ),
        "confidence": _read(
            recommendation,
            "confidence",
            default=0,
        ),
    }
    has_modern_priority = any(
        (
            _text(modern_priority["ticker"]),
            _text(modern_priority["reason"]),
            _text(modern_priority["warning"]),
            _text(modern_priority["action"]),
            _int(modern_priority["confidence"]),
        )
    )

    if not priority and has_modern_priority:
        priority = modern_priority

    if not priority:
        priority = _read(ranking, "priority", default={})

    if isinstance(priority, str):
        return {
            "type": "GENERAL",
            "ticker": "",
            "reason": priority,
            "warning": "",
            "action": "",
            "confidence": 0,
        }

    return {
        "type": _text(
            _read(priority, "priority_type", "type", default="GENERAL")
        ).upper() or "GENERAL",
        "ticker": _text(_read(priority, "ticker", default="")),
        "reason": _text(_read(priority, "reason", default="")),
        "warning": _text(_read(priority, "warning", default="")),
        "action": _text(_read(priority, "action", default="")),
        "confidence": _int(_read(priority, "confidence", default=0)),
    }


def _rule_impacts(source: Any) -> list[dict[str, Any]]:
    """Normalizuje wyjaśnialny wpływ reguł Readiness Score."""

    impacts = _items(
        _read(source, "rule_impacts", default=[])
    )

    normalized: list[dict[str, Any]] = []

    for impact in impacts:
        rule_name = _text(
            _read(
                impact,
                "rule_name",
                "name",
                default="",
            )
        )
        if not rule_name:
            continue

        normalized.append(
            {
                "rule_name": rule_name,
                "raw_score": _int(
                    _read(impact, "raw_score", default=0)
                ),
                "weight": _float(
                    _read(impact, "weight", default=1.0)
                ),
                "weighted_score": _int(
                    _read(
                        impact,
                        "weighted_score",
                        "score",
                        default=0,
                    )
                ),
            }
        )

    return normalized


def _main_recommendation(snapshot: Any) -> dict[str, Any]:
    source = _read(snapshot, "recommendation", default={})
    level = _text(
        _read(source, "level", "recommendation", default="HOLD")
    ).upper()

    aliases = {
        "KUP": "BUY",
        "BUY": "BUY",
        "WAIT": "HOLD",
        "HOLD": "HOLD",
        "CZEKAJ": "HOLD",
        "SELL": "SELL",
        "SPRZEDAJ": "SELL",
        "REDUCE": "SELL",
    }

    return {
        "level": aliases.get(level, "HOLD"),
        "readiness_score": max(
            0,
            min(
                100,
                _int(
                    _read(
                        source,
                        "readiness_score",
                        "score",
                        default=0,
                    )
                ),
            ),
        ),
        "confidence": _int(_read(source, "confidence", default=0)),
        "risk": _risk(_read(source, "risk", default="UNKNOWN")),
        "summary": _text(
            _read(source, "summary", "message", default="")
        ),
        "next_action": _text(
            _read(source, "next_action", "action", default="")
        ),
        "reasons": _strings(_read(source, "reasons", default=[])),
        "warnings": _strings(_read(source, "warnings", default=[])),
        "rule_impacts": _rule_impacts(source),
    }


def _action_plan(snapshot: Any) -> dict[str, Any] | None:
    source = _read(
        snapshot,
        "action_recommendation",
        "action_plan",
        default=None,
    )
    if source is None:
        return None

    ticker = _text(_read(source, "ticker", default="")).upper()
    if not ticker:
        return None

    def optional_price(*names: str) -> float | None:
        value = _float(_read(source, *names, default=0.0))
        return value if value > 0 else None

    return {
        "ticker": ticker,
        "action": _text(
            _read(source, "action", default="OBSERWUJ")
        ).upper() or "OBSERWUJ",
        "status": _text(
            _read(source, "status", default="INCOMPLETE")
        ).upper() or "INCOMPLETE",
        "suggested_quantity": max(
            0,
            _int(
                _read(
                    source,
                    "suggested_quantity",
                    "quantity",
                    default=0,
                )
            ),
        ),
        "estimated_cost": max(
            0.0,
            _float(
                _read(
                    source,
                    "estimated_cost",
                    "amount_pln",
                    default=0.0,
                )
            ),
        ),
        "entry_from": optional_price("entry_from"),
        "entry_to": optional_price("entry_to"),
        "max_entry": optional_price("max_entry"),
        "stop_loss": optional_price("stop_loss"),
        "take_profit": optional_price("take_profit"),
        "buy_strength": max(
            0,
            min(
                100,
                _int(_read(source, "buy_strength", default=0)),
            ),
        ),
        "confidence": max(
            0,
            min(
                100,
                _int(_read(source, "confidence", default=0)),
            ),
        ),
        "risk": _risk(
            _read(source, "risk", default="UNKNOWN")
        ),
        "priority": max(
            0,
            min(
                100,
                _int(_read(source, "priority", default=0)),
            ),
        ),
        "reasons": _strings(
            _read(source, "reasons", default=[])
        ),
        "warnings": _strings(
            _read(source, "warnings", default=[])
        ),
    }


def _normalize_item(item: Any, priority: int) -> dict[str, Any]:
    current_price = _float(
        _read(
            item,
            "current_price",
            "price",
            "market_price",
            default=0,
        )
    )
    fair_value = _optional_float(
        _read(item, "fair_value", default=None)
    )
    if fair_value is not None and fair_value <= 0:
        fair_value = None

    has_valuation = bool(
        _read(
            item,
            "has_valuation",
            default=fair_value is not None,
        )
    ) and fair_value is not None

    margin = _optional_float(
        _read(
            item,
            "margin_of_safety_pct",
            "margin",
            "upside_pct",
            default=None,
        )
    )
    if (
        margin is None
        and current_price > 0
        and fair_value is not None
    ):
        margin = (fair_value / current_price - 1.0) * 100.0
    if not has_valuation:
        margin = None

    positive = _strings(
        _read(
            item,
            "positive_factors",
            "reasons",
            "strengths",
            default=[],
        )
    )
    negative = _strings(
        _read(
            item,
            "negative_factors",
            "warnings",
            "weaknesses",
            default=[],
        )
    )
    explanation = _text(
        _read(
            item,
            "explanation",
            "summary",
            "reason",
            default="",
        )
    )
    if not explanation:
        explanation = positive[0] if positive else ""

    investment_action = _investment_action(item)
    portfolio_policy = _portfolio_policy(item)
    event_context = _event_context(item)
    final_guidance = _final_guidance(
        investment_action,
        portfolio_policy["portfolio_action"],
    )
    recommendation = _recommendation(item)
    risk = _risk(_read(item, "risk", default="UNKNOWN"))
    financial_guard = _hard_financial_risk_guard(item)
    guarded = _apply_hard_financial_risk_guard(
        recommendation=recommendation,
        investment_action=investment_action,
        risk=risk,
        final_guidance=final_guidance,
        guard=financial_guard,
    )

    return {
        "ticker": _text(_read(item, "ticker", default="")).upper(),
        "name": _text(
            _read(item, "name", "company_name", default="")
        ),
        "market": _text(_read(item, "market", default="")).upper(),
        "recommendation": guarded["recommendation"],
        "investment_action": guarded["investment_action"],
        "portfolio_constraint": portfolio_policy["portfolio_constraint"],
        "portfolio_action": portfolio_policy["portfolio_action"],
        "current_weight_pct": portfolio_policy["current_weight_pct"],
        "max_weight_pct": portfolio_policy["max_weight_pct"],
        "portfolio_constraint_reason": portfolio_policy["portfolio_constraint_reason"],
        "final_guidance": guarded["final_guidance"],
        "event_days": event_context["event_days"],
        "event_type": event_context["event_type"],
        "event_context": event_context["event_context"],
        "score": max(0, min(100, _int(_read(item, "score", default=0)))),
        "confidence": max(
            0,
            min(100, _int(_read(item, "confidence", default=0))),
        ),
        "risk": guarded["risk"],
        "priority": priority,
        "current_price": current_price,
        "fair_value": fair_value,
        "margin_of_safety_pct": margin,
        "has_valuation": has_valuation,
        "fair_value_source": _text(
            _read(item, "fair_value_source", default="")
        ).upper(),
        "valuation_confidence": _optional_int(
            _read(item, "valuation_confidence", default=None)
        ),
        "valuation_rating": _text(
            _read(item, "valuation_rating", default="")
        ),
        "valuation_created_at": _text(
            _read(item, "valuation_created_at", default="")
        ),
        "buy_strength": max(
            0,
            min(100, _int(_read(item, "buy_strength", default=0))),
        ),
        "sell_strength": max(
            0,
            min(100, _int(_read(item, "sell_strength", default=0))),
        ),
        "explanation": explanation,
        "positive_factors": positive,
        "negative_factors": negative,
        "next_action": _text(
            _read(item, "next_action", "action", default="")
        ),
    }



def _portfolio_health(snapshot: Any) -> dict[str, Any] | None:
    source = _read(snapshot, "portfolio_health", default=None)
    if source is None:
        return None

    alerts = []
    for alert in _items(_read(source, "alerts", default=[])):
        code = _text(_read(alert, "code", default=""))
        if not code:
            continue
        alerts.append(
            {
                "code": code,
                "severity": _text(
                    _read(alert, "severity", default="MEDIUM")
                ).upper() or "MEDIUM",
                "title": _text(_read(alert, "title", default="")),
                "message": _text(_read(alert, "message", default="")),
                "ticker": _text(_read(alert, "ticker", default="")),
                "value": _optional_float(
                    _read(alert, "value", default=None)
                ),
                "threshold": _optional_float(
                    _read(alert, "threshold", default=None)
                ),
            }
        )

    recommendations = []
    for recommendation in _items(
        _read(source, "recommendations", default=[])
    ):
        code = _text(_read(recommendation, "code", default=""))
        if not code:
            continue
        recommendations.append(
            {
                "code": code,
                "priority": _int(
                    _read(recommendation, "priority", default=0)
                ),
                "title": _text(
                    _read(recommendation, "title", default="")
                ),
                "action": _text(
                    _read(recommendation, "action", default="")
                ),
                "reason": _text(
                    _read(recommendation, "reason", default="")
                ),
                "ticker": _text(
                    _read(recommendation, "ticker", default="")
                ),
            }
        )

    return {
        "overall_score": max(
            0,
            min(100, _int(_read(source, "overall_score", default=0))),
        ),
        "risk_score": max(
            0,
            min(100, _int(_read(source, "risk_score", default=0))),
        ),
        "risk_level": _risk(
            _read(source, "risk_level", default="UNKNOWN")
        ),
        "diversification_score": max(
            0,
            min(
                100,
                _int(
                    _read(
                        source,
                        "diversification_score",
                        default=0,
                    )
                ),
            ),
        ),
        "cash_score": max(
            0,
            min(100, _int(_read(source, "cash_score", default=0))),
        ),
        "concentration_score": max(
            0,
            min(
                100,
                _int(
                    _read(
                        source,
                        "concentration_score",
                        default=0,
                    )
                ),
            ),
        ),
        "sector_score": max(
            0,
            min(100, _int(_read(source, "sector_score", default=0))),
        ),
        "market_score": max(
            0,
            min(100, _int(_read(source, "market_score", default=0))),
        ),
        "currency_score": max(
            0,
            min(100, _int(_read(source, "currency_score", default=0))),
        ),
        "cash_pct": _float(_read(source, "cash_pct", default=0)),
        "largest_position_ticker": _text(
            _read(source, "largest_position_ticker", default="")
        ),
        "largest_position_pct": _float(
            _read(source, "largest_position_pct", default=0)
        ),
        "largest_market": _text(
            _read(source, "largest_market", default="")
        ),
        "largest_market_pct": _float(
            _read(source, "largest_market_pct", default=0)
        ),
        "largest_currency": _text(
            _read(source, "largest_currency", default="")
        ),
        "largest_currency_pct": _float(
            _read(source, "largest_currency_pct", default=0)
        ),
        "sector_data_coverage_pct": _float(
            _read(source, "sector_data_coverage_pct", default=0)
        ),
        "alerts": alerts,
        "recommendations": recommendations,
    }

def build_decision_center_response(snapshot: Any) -> dict[str, Any]:
    sources = _decision_sources(snapshot)
    normalized = [
        _normalize_item(item, index)
        for index, item in enumerate(sources, start=1)
        if _text(_read(item, "ticker", default=""))
    ]

    normalized.sort(
        key=lambda item: (
            -item["score"],
            -item["confidence"],
            item["ticker"],
        )
    )
    for index, item in enumerate(normalized, start=1):
        item["priority"] = index

    summary = {
        "total": len(normalized),
        "buy": sum(
            item["recommendation"] == "BUY"
            for item in normalized
        ),
        "hold": sum(
            item["recommendation"] == "HOLD"
            for item in normalized
        ),
        "sell": sum(
            item["recommendation"] == "SELL"
            for item in normalized
        ),
        "high_risk": sum(
            item["risk"] == "HIGH"
            for item in normalized
        ),
    }

    ranking = _read(snapshot, "ranking", default={})
    generated_at = _text(
        _read(snapshot, "generated_at", "created_at", default="")
    )
    if not generated_at:
        generated_at = datetime.now(timezone.utc).isoformat()

    return {
        "generated_at": generated_at,
        "portfolio_score": _int(
            _read(
                ranking,
                "portfolio_score",
                default=_read(snapshot, "portfolio_score", default=0),
            )
        ),
        "summary": summary,
        "priority": _priority(snapshot),
        "recommendation": _main_recommendation(snapshot),
        "action_plan": _action_plan(snapshot),
        "portfolio_health": _portfolio_health(snapshot),
        "items": normalized,
    }


def find_decision(
    response: dict[str, Any],
    ticker: str,
) -> dict[str, Any] | None:
    normalized = _text(ticker).upper()
    return next(
        (
            item
            for item in response.get("items", [])
            if _text(item.get("ticker")).upper() == normalized
        ),
        None,
    )
