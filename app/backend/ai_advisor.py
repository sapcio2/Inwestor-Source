from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable


def _read(value: Any, *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(value, dict) and name in value:
            return value[name]
        if value is not None and hasattr(value, name):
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


def _text(value: Any) -> str:
    return str(value or "").strip()


def _int(value: Any) -> int:
    try:
        return int(round(float(value or 0)))
    except (TypeError, ValueError):
        return 0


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


def _risk(value: Any) -> str:
    normalized = _text(value).upper()
    return {
        "LOW": "LOW",
        "NISKIE": "LOW",
        "MEDIUM": "MEDIUM",
        "MODERATE": "MEDIUM",
        "ŚREDNIE": "MEDIUM",
        "HIGH": "HIGH",
        "WYSOKIE": "HIGH",
    }.get(normalized, "UNKNOWN")


def _advisor_item(source: Any) -> dict[str, Any] | None:
    if source is None:
        return None

    return {
        "priority": max(
            0,
            min(100, _int(_read(source, "priority", default=0))),
        ),
        "category": _text(
            _read(source, "category", default="PORTFOLIO")
        ).upper() or "PORTFOLIO",
        "title": _text(_read(source, "title", default="")),
        "summary": _text(_read(source, "summary", default="")),
        "reason": _text(_read(source, "reason", default="")),
        "action": _text(_read(source, "action", default="")),
        "expected_impact": _int(
            _read(source, "expected_impact", default=0)
        ),
        "affected_ticker": _text(
            _read(source, "affected_ticker", default="")
        ).upper(),
        "confidence": max(
            0,
            min(100, _int(_read(source, "confidence", default=0))),
        ),
        "blocking_issue": _text(
            _read(source, "blocking_issue", default="")
        ),
        "source_code": _text(
            _read(source, "source_code", default="")
        ).upper(),
    }


def _portfolio_alert(source: Any) -> dict[str, Any]:
    return {
        "code": _text(_read(source, "code", default="")).upper(),
        "severity": _text(
            _read(source, "severity", default="MEDIUM")
        ).upper() or "MEDIUM",
        "title": _text(_read(source, "title", default="")),
        "message": _text(_read(source, "message", default="")),
        "ticker": _text(_read(source, "ticker", default="")).upper(),
        "value": _optional_float(
            _read(source, "value", default=None)
        ),
        "threshold": _optional_float(
            _read(source, "threshold", default=None)
        ),
    }


def _portfolio_recommendation(source: Any) -> dict[str, Any]:
    return {
        "code": _text(_read(source, "code", default="")).upper(),
        "priority": max(
            0,
            min(100, _int(_read(source, "priority", default=0))),
        ),
        "title": _text(_read(source, "title", default="")),
        "action": _text(_read(source, "action", default="")),
        "reason": _text(_read(source, "reason", default="")),
        "ticker": _text(_read(source, "ticker", default="")).upper(),
    }


def _portfolio_health(source: Any) -> dict[str, Any] | None:
    if source is None:
        return None

    alerts = [
        _portfolio_alert(item)
        for item in _items(_read(source, "alerts", default=[]))
        if _text(_read(item, "code", default=""))
    ]
    recommendations = [
        _portfolio_recommendation(item)
        for item in _items(
            _read(source, "recommendations", default=[])
        )
        if _text(_read(item, "code", default=""))
    ]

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
        "cash_pct": _float(_read(source, "cash_pct", default=0)),
        "largest_position_ticker": _text(
            _read(source, "largest_position_ticker", default="")
        ).upper(),
        "largest_position_pct": _float(
            _read(source, "largest_position_pct", default=0)
        ),
        "largest_market": _text(
            _read(source, "largest_market", default="")
        ).upper(),
        "largest_market_pct": _float(
            _read(source, "largest_market_pct", default=0)
        ),
        "largest_currency": _text(
            _read(source, "largest_currency", default="")
        ).upper(),
        "largest_currency_pct": _float(
            _read(source, "largest_currency_pct", default=0)
        ),
        "sector_data_coverage_pct": _float(
            _read(source, "sector_data_coverage_pct", default=0)
        ),
        "alerts": alerts,
        "recommendations": recommendations,
    }


def _market_breadth(snapshot: Any) -> dict[str, Any] | None:
    market_context = _read(snapshot, "market_context", default=None)
    breadth = _read(market_context, "breadth", default=None)

    if breadth is None:
        return None

    return {
        "state": _text(
            _read(breadth, "state", default="UNKNOWN")
        ).upper() or "UNKNOWN",
        "confidence": max(
            0,
            min(
                100,
                _int(_read(breadth, "confidence", default=0)),
            ),
        ),
        "advances": (
            _int(_read(breadth, "advances", default=0))
            if _read(breadth, "advances", default=None) is not None
            else None
        ),
        "declines": (
            _int(_read(breadth, "declines", default=0))
            if _read(breadth, "declines", default=None) is not None
            else None
        ),
        "unchanged": (
            _int(_read(breadth, "unchanged", default=0))
            if _read(breadth, "unchanged", default=None) is not None
            else None
        ),
        "advancing_pct": _optional_float(
            _read(breadth, "advancing_pct", default=None)
        ),
        "above_ma_pct": _optional_float(
            _read(breadth, "above_ma_pct", default=None)
        ),
        "summary": _text(
            _read(breadth, "summary", default="")
        ),
        "source": _text(
            _read(breadth, "source", default="FOUNDATION")
        ).upper() or "FOUNDATION",
    }


def _market_regime(snapshot: Any) -> dict[str, Any] | None:
    market_context = _read(snapshot, "market_context", default=None)
    regime = _read(market_context, "regime", default=None)

    if regime is None:
        return None

    return {
        "regime": _text(
            _read(regime, "regime", default="UNKNOWN")
        ).upper() or "UNKNOWN",
        "confidence": max(
            0,
            min(
                100,
                _int(_read(regime, "confidence", default=0)),
            ),
        ),
        "summary": _text(
            _read(regime, "summary", default="")
        ),
        "recommended_exposure_pct": max(
            0,
            min(
                100,
                _int(
                    _read(
                        regime,
                        "recommended_exposure_pct",
                        default=50,
                    )
                ),
            ),
        ),
        "position_size_pct": max(
            0,
            min(
                100,
                _int(_read(regime, "position_size_pct", default=50)),
            ),
        ),
        "cash_target_min_pct": max(
            0,
            min(
                100,
                _int(_read(regime, "cash_target_min_pct", default=25)),
            ),
        ),
        "cash_target_max_pct": max(
            0,
            min(
                100,
                _int(_read(regime, "cash_target_max_pct", default=40)),
            ),
        ),
        "buy_policy": _text(
            _read(regime, "buy_policy", default="")
        ),
        "risk_multiplier": _float(
            _read(regime, "risk_multiplier", default=0.6)
        ),
        "source": _text(
            _read(regime, "source", default="ENGINE")
        ).upper() or "ENGINE",
    }


def _transaction_sizing(snapshot: Any) -> dict[str, Any] | None:
    advisor = _read(snapshot, "ai_advisor", default=None)
    sizing = _read(advisor, "transaction_sizing", default=None)

    if sizing is None:
        return None

    return {
        "ticker": _text(_read(sizing, "ticker", default="")).upper(),
        "status": _text(
            _read(sizing, "status", default="INSUFFICIENT_DATA")
        ).upper() or "INSUFFICIENT_DATA",
        "suggested_quantity": max(
            0,
            _int(_read(sizing, "suggested_quantity", default=0)),
        ),
        "suggested_amount": max(
            0.0,
            _float(_read(sizing, "suggested_amount", default=0.0)),
        ),
        "standard_amount": max(
            0.0,
            _float(_read(sizing, "standard_amount", default=0.0)),
        ),
        "regime_adjusted_amount": max(
            0.0,
            _float(
                _read(sizing, "regime_adjusted_amount", default=0.0)
            ),
        ),
        "max_position_amount": max(
            0.0,
            _float(_read(sizing, "max_position_amount", default=0.0)),
        ),
        "available_cash": max(
            0.0,
            _float(_read(sizing, "available_cash", default=0.0)),
        ),
        "cash_after_purchase": max(
            0.0,
            _float(_read(sizing, "cash_after_purchase", default=0.0)),
        ),
        "cash_pct_after_purchase": max(
            0.0,
            _float(
                _read(sizing, "cash_pct_after_purchase", default=0.0)
            ),
        ),
        "position_weight_after_pct": max(
            0.0,
            _float(
                _read(
                    sizing,
                    "position_weight_after_pct",
                    default=0.0,
                )
            ),
        ),
        "position_size_pct": max(
            0,
            min(
                100,
                _int(_read(sizing, "position_size_pct", default=0)),
            ),
        ),
        "blocking_reason": _text(
            _read(sizing, "blocking_reason", default="")
        ),
        "summary": _text(_read(sizing, "summary", default="")),
        "max_affordable_amount": max(
            0.0,
            _float(
                _read(sizing, "max_affordable_amount", default=0.0)
            ),
        ),
        "missing_cash_for_standard_amount": max(
            0.0,
            _float(
                _read(
                    sizing,
                    "missing_cash_for_standard_amount",
                    default=0.0,
                )
            ),
        ),
        "standard_amount_usage_pct": max(
            0.0,
            _float(
                _read(
                    sizing,
                    "standard_amount_usage_pct",
                    default=0.0,
                )
            ),
        ),
        "required_cash_buffer_amount": max(
            0.0,
            _float(
                _read(
                    sizing,
                    "required_cash_buffer_amount",
                    default=0.0,
                )
            ),
        ),
        "missing_cash_to_start_purchase": max(
            0.0,
            _float(
                _read(
                    sizing,
                    "missing_cash_to_start_purchase",
                    default=0.0,
                )
            ),
        ),
    }


def _action_plan_steps(snapshot: Any) -> dict[str, Any] | None:
    advisor = _read(snapshot, "ai_advisor", default=None)
    plan = _read(advisor, "action_plan_steps", default=None)

    if plan is None:
        return None

    steps = []
    for raw in _items(_read(plan, "steps", default=[])):
        steps.append(
            {
                "order": max(
                    1,
                    _int(_read(raw, "order", default=len(steps) + 1)),
                ),
                "title": _text(_read(raw, "title", default="")),
                "detail": _text(_read(raw, "detail", default="")),
                "status": _text(
                    _read(raw, "status", default="PENDING")
                ) or "PENDING",
            }
        )

    steps.sort(key=lambda item: int(item["order"]))

    return {
        "status": _text(_read(plan, "status", default="")),
        "headline": _text(
            _read(plan, "headline", default="Plan działania")
        ) or "Plan działania",
        "steps": steps,
    }


def _advisor_confidence(snapshot: Any) -> dict[str, Any] | None:
    advisor = _read(snapshot, "ai_advisor", default=None)
    confidence = _read(advisor, "advisor_confidence", default=None)

    if confidence is None:
        return None

    def factor(raw: Any) -> dict[str, Any]:
        return {
            "code": _text(_read(raw, "code", default="")),
            "label": _text(_read(raw, "label", default="")),
            "impact": max(
                0,
                _int(_read(raw, "impact", default=0)),
            ),
            "direction": _text(
                _read(raw, "direction", default="NEGATIVE")
            ) or "NEGATIVE",
            "detail": _text(_read(raw, "detail", default="")),
        }

    return {
        "score": max(
            0,
            min(
                100,
                _int(_read(confidence, "score", default=0)),
            ),
        ),
        "level": _text(
            _read(confidence, "level", default="VERY_LOW")
        ) or "VERY_LOW",
        "summary": _text(
            _read(confidence, "summary", default="")
        ),
        "positive_factors": [
            factor(item)
            for item in _items(
                _read(confidence, "positive_factors", default=[])
            )
        ],
        "negative_factors": [
            factor(item)
            for item in _items(
                _read(confidence, "negative_factors", default=[])
            )
        ],
        "components": [
            factor(item)
            for item in _items(
                _read(confidence, "components", default=[])
            )
        ],
    }


def _advisor_explainability(
    snapshot: Any,
) -> dict[str, Any] | None:
    advisor = _read(snapshot, "ai_advisor", default=None)
    explanation = _read(
        advisor,
        "advisor_explainability",
        default=None,
    )

    if explanation is None:
        return None

    def reason(raw: Any) -> dict[str, Any]:
        return {
            "order": max(
                1,
                _int(_read(raw, "order", default=1)),
            ),
            "code": _text(_read(raw, "code", default="")),
            "title": _text(_read(raw, "title", default="")),
            "detail": _text(_read(raw, "detail", default="")),
            "impact": max(
                0,
                min(
                    100,
                    _int(_read(raw, "impact", default=0)),
                ),
            ),
            "tone": _text(
                _read(raw, "tone", default="CAUTION")
            ) or "CAUTION",
        }

    positive = [
        reason(item)
        for item in _items(
            _read(explanation, "positive_reasons", default=[])
        )
    ]
    caution = [
        reason(item)
        for item in _items(
            _read(explanation, "caution_reasons", default=[])
        )
    ]
    positive.sort(key=lambda item: int(item["order"]))
    caution.sort(key=lambda item: int(item["order"]))

    return {
        "headline": _text(
            _read(
                explanation,
                "headline",
                default="Dlaczego AI podjęła taką decyzję?",
            )
        ) or "Dlaczego AI podjęła taką decyzję?",
        "primary_reason": _text(
            _read(explanation, "primary_reason", default="")
        ),
        "positive_reasons": positive,
        "caution_reasons": caution,
    }


def build_ai_advisor_response(snapshot: Any) -> dict[str, Any]:
    source = _read(snapshot, "ai_advisor", default=None)

    if source is None:
        generated_at = _text(
            _read(snapshot, "generated_at", default="")
        ) or datetime.now(timezone.utc).isoformat()

        return {
            "generated_at": generated_at,
            "headline": "Brak raportu AI Advisor",
            "summary": "Raport AI Advisor nie jest jeszcze dostępny.",
            "primary_decision": None,
            "best_opportunity": None,
            "largest_risk": None,
            "recommendations": [],
            "portfolio_health": _portfolio_health(
                _read(snapshot, "portfolio_health", default=None)
            ),
            "market_breadth": _market_breadth(snapshot),
            "market_regime": _market_regime(snapshot),
            "transaction_sizing": _transaction_sizing(snapshot),
            "action_plan_steps": _action_plan_steps(snapshot),
            "advisor_confidence": _advisor_confidence(snapshot),
            "advisor_explainability": _advisor_explainability(snapshot),
        }

    generated_at = _text(
        _read(snapshot, "generated_at", default="")
    ) or datetime.now(timezone.utc).isoformat()

    recommendations = [
        item
        for item in (
            _advisor_item(raw)
            for raw in _items(
                _read(source, "recommendations", default=[])
            )
        )
        if item is not None
    ]

    recommendations.sort(
        key=lambda item: (
            -int(item["priority"]),
            str(item["category"]),
            str(item["affected_ticker"]),
            str(item["source_code"]),
        )
    )

    return {
        "generated_at": generated_at,
        "headline": _text(
            _read(source, "headline", default="")
        ) or "Brak pilnych działań",
        "summary": _text(_read(source, "summary", default="")),
        "primary_decision": _advisor_item(
            _read(source, "primary", default=None)
        ),
        "best_opportunity": _advisor_item(
            _read(source, "opportunity", default=None)
        ),
        "largest_risk": _advisor_item(
            _read(source, "risk", default=None)
        ),
        "recommendations": recommendations,
        "portfolio_health": _portfolio_health(
            _read(snapshot, "portfolio_health", default=None)
        ),
        "market_breadth": _market_breadth(snapshot),
        "market_regime": _market_regime(snapshot),
        "transaction_sizing": _transaction_sizing(snapshot),
        "action_plan_steps": _action_plan_steps(snapshot),
        "advisor_confidence": _advisor_confidence(snapshot),
        "advisor_explainability": _advisor_explainability(snapshot),
    }
