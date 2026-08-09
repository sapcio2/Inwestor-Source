"""Decision Evidence Context.

RC1.8.1a foundation layer.

This module does not create or override investment recommendations.
It normalizes already available decision inputs into a transparent evidence
context that can later be consumed by Decision Center / Composite Decision
Details.

The builder is intentionally dependency-light and accepts dictionaries so it
can be integrated incrementally with existing engines.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping


def _num(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _text(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip()


def _clamp(value: float | None, low: float = 0.0, high: float = 100.0) -> float | None:
    if value is None:
        return None
    return max(low, min(high, float(value)))


@dataclass(frozen=True)
class EvidenceItem:
    code: str
    category: str
    label: str
    value: float | str | None
    confidence_pct: float | None
    available: bool
    direction: str
    reason: str


@dataclass(frozen=True)
class DecisionEvidenceContext:
    market: str
    ticker: str
    rating: str
    score: float | None
    confidence_pct: float | None
    evidence_quality: str
    positive_evidence: tuple[EvidenceItem, ...]
    negative_evidence: tuple[EvidenceItem, ...]
    neutral_evidence: tuple[EvidenceItem, ...]
    missing_evidence: tuple[EvidenceItem, ...]
    portfolio_constraint: str
    portfolio_constraint_reason: str
    market_state: str
    market_breadth_state: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _direction_from_score(score: float | None) -> str:
    if score is None:
        return "MISSING"
    if score >= 65.0:
        return "POSITIVE"
    if score <= 40.0:
        return "NEGATIVE"
    return "NEUTRAL"


def _quality_from_components(items: list[EvidenceItem]) -> str:
    available = [item for item in items if item.available]
    if not items or not available:
        return "INSUFFICIENT"

    coverage = len(available) / len(items) * 100.0
    confidences = [
        item.confidence_pct
        for item in available
        if item.confidence_pct is not None
    ]
    avg_conf = (
        sum(confidences) / len(confidences)
        if confidences
        else 0.0
    )

    if coverage >= 90.0 and avg_conf >= 70.0:
        return "HIGH"
    if coverage >= 70.0 and avg_conf >= 55.0:
        return "MEDIUM"
    if coverage >= 40.0:
        return "LOW"
    return "INSUFFICIENT"


def _component(
    *,
    code: str,
    category: str,
    label: str,
    source: Mapping[str, Any] | None,
    score_keys: tuple[str, ...],
    confidence_keys: tuple[str, ...] = ("confidence_pct", "confidence"),
    reason_keys: tuple[str, ...] = ("reason", "summary", "explanation"),
) -> EvidenceItem:
    data = dict(source or {})

    score = None
    for key in score_keys:
        score = _num(data.get(key))
        if score is not None:
            break

    confidence = None
    for key in confidence_keys:
        confidence = _num(data.get(key))
        if confidence is not None:
            break

    reason = ""
    for key in reason_keys:
        reason = _text(data.get(key))
        if reason:
            break

    available = bool(data) and score is not None
    direction = _direction_from_score(score)

    return EvidenceItem(
        code=code,
        category=category,
        label=label,
        value=score,
        confidence_pct=_clamp(confidence),
        available=available,
        direction=direction,
        reason=reason,
    )


def build_decision_evidence_context(
    *,
    market: str,
    ticker: str,
    composite: Mapping[str, Any] | None = None,
    valuation: Mapping[str, Any] | None = None,
    financial_health: Mapping[str, Any] | None = None,
    growth: Mapping[str, Any] | None = None,
    quality: Mapping[str, Any] | None = None,
    market_context: Mapping[str, Any] | None = None,
    portfolio_context: Mapping[str, Any] | None = None,
) -> DecisionEvidenceContext:
    """Build a normalized evidence view without changing the recommendation.

    The function deliberately does not calculate BUY/HOLD/REDUCE.  It exposes
    the evidence that existing decision engines already produced.
    """

    composite = dict(composite or {})
    market_context = dict(market_context or {})
    portfolio_context = dict(portfolio_context or {})

    components = [
        _component(
            code="VALUATION",
            category="VALUATION",
            label="Wycena / Fair Value",
            source=valuation,
            score_keys=("score", "valuation_score", "fair_value_score"),
        ),
        _component(
            code="FINANCIAL_HEALTH",
            category="FUNDAMENTALS",
            label="Financial Health",
            source=financial_health,
            score_keys=("score", "financial_health_score", "overall_score"),
        ),
        _component(
            code="GROWTH",
            category="FUNDAMENTALS",
            label="Wzrost",
            source=growth,
            score_keys=("score", "growth_score", "overall_score"),
        ),
        _component(
            code="QUALITY",
            category="FUNDAMENTALS",
            label="Jakość",
            source=quality,
            score_keys=("score", "quality_score", "overall_score"),
        ),
    ]

    positive = tuple(item for item in components if item.direction == "POSITIVE")
    negative = tuple(item for item in components if item.direction == "NEGATIVE")
    neutral = tuple(item for item in components if item.direction == "NEUTRAL")
    missing = tuple(item for item in components if item.direction == "MISSING")

    score = _num(composite.get("score"))
    confidence = _num(
        composite.get("confidence_pct", composite.get("confidence"))
    )

    breadth = market_context.get("breadth")
    breadth_state = ""
    if isinstance(breadth, Mapping):
        breadth_state = _text(breadth.get("state"), "UNKNOWN")
    if not breadth_state:
        breadth_state = _text(
            market_context.get("breadth_state"),
            "UNKNOWN",
        )

    return DecisionEvidenceContext(
        market=_text(market).upper(),
        ticker=_text(ticker).upper(),
        rating=_text(
            composite.get("rating", composite.get("recommendation")),
            "INCOMPLETE",
        ).upper(),
        score=_clamp(score),
        confidence_pct=_clamp(confidence),
        evidence_quality=_quality_from_components(components),
        positive_evidence=positive,
        negative_evidence=negative,
        neutral_evidence=neutral,
        missing_evidence=missing,
        portfolio_constraint=_text(
            portfolio_context.get("portfolio_constraint"),
            "UNKNOWN",
        ).upper(),
        portfolio_constraint_reason=_text(
            portfolio_context.get("portfolio_constraint_reason")
        ),
        market_state=_text(
            market_context.get(
                "state",
                market_context.get(
                    "market_phase",
                    market_context.get("buying_environment"),
                ),
            ),
            "UNKNOWN",
        ).upper(),
        market_breadth_state=breadth_state.upper(),
    )


__all__ = [
    "DecisionEvidenceContext",
    "EvidenceItem",
    "build_decision_evidence_context",
]
