from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


DEFAULT_COMPONENT_WEIGHTS: dict[str, float] = {
    "VALUATION": 0.30,
    "FINANCIAL_HEALTH": 0.30,
    "GROWTH": 0.20,
    "QUALITY": 0.20,
}

COMPONENT_ORDER: tuple[str, ...] = (
    "VALUATION",
    "FINANCIAL_HEALTH",
    "GROWTH",
    "QUALITY",
)


@dataclass(frozen=True)
class CompositeComponent:
    name: str
    available: bool
    raw_score: float | None
    normalized_score: float | None
    configured_weight: float
    effective_weight: float
    weighted_contribution: float | None
    confidence_pct: float | None = None
    source: str | None = None
    explanation: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "available": self.available,
            "raw_score": self.raw_score,
            "normalized_score": self.normalized_score,
            "configured_weight": self.configured_weight,
            "effective_weight": self.effective_weight,
            "weighted_contribution": self.weighted_contribution,
            "confidence_pct": self.confidence_pct,
            "source": self.source,
            "explanation": self.explanation,
        }


def clamp_score(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def investment_rating(score: float | None) -> str:
    if score is None:
        return "INCOMPLETE"
    if score >= 85.0:
        return "STRONG_BUY"
    if score >= 70.0:
        return "BUY"
    if score >= 50.0:
        return "HOLD"
    if score >= 30.0:
        return "REDUCE"
    return "SELL"


def normalize_upside_pct(upside_pct: float | None) -> float | None:
    """Map valuation upside into a stable 0–100 score.

    -50% or worse -> 0
      0%          -> 50
    +50% or better-> 100
    """
    if upside_pct is None:
        return None
    return clamp_score(50.0 + float(upside_pct))


def normalize_percent_score(value: float | None) -> float | None:
    """Normalize an already percentage-like score to 0–100."""
    if value is None:
        return None
    return clamp_score(float(value))


def _component_payload(
    name: str,
    payload: Mapping[str, Any] | None,
) -> dict[str, Any]:
    data = dict(payload or {})
    return {
        "name": name,
        "score": data.get("score"),
        "confidence_pct": data.get("confidence_pct"),
        "source": data.get("source"),
        "explanation": data.get("explanation"),
    }


def composite_rating(
    *,
    valuation: Mapping[str, Any] | None = None,
    financial_health: Mapping[str, Any] | None = None,
    growth: Mapping[str, Any] | None = None,
    quality: Mapping[str, Any] | None = None,
    weights: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Build a Composite Investment Score from independent 0–100 components.

    Missing components are not treated as zero. The score is re-normalized
    across available components while coverage exposes how much of the
    configured model is actually present.
    """
    configured = dict(DEFAULT_COMPONENT_WEIGHTS)
    if weights is not None:
        for key, value in weights.items():
            key = str(key).upper()
            if key not in configured:
                raise ValueError(f"Nieznany komponent Composite Rating: {key}")
            value = float(value)
            if value < 0.0:
                raise ValueError("Wagi Composite Rating nie mogą być ujemne.")
            configured[key] = value

    total_configured_weight = sum(configured.values())
    if total_configured_weight <= 0.0:
        raise ValueError("Suma wag Composite Rating musi być większa od zera.")

    sources = {
        "VALUATION": _component_payload("VALUATION", valuation),
        "FINANCIAL_HEALTH": _component_payload("FINANCIAL_HEALTH", financial_health),
        "GROWTH": _component_payload("GROWTH", growth),
        "QUALITY": _component_payload("QUALITY", quality),
    }

    available_names = [
        name
        for name in COMPONENT_ORDER
        if sources[name]["score"] is not None
    ]
    available_configured_weight = sum(configured[name] for name in available_names)

    components: list[CompositeComponent] = []
    weighted_score = 0.0

    for name in COMPONENT_ORDER:
        source = sources[name]
        raw = source["score"]
        available = raw is not None and configured[name] > 0.0
        normalized = clamp_score(raw) if available else None
        effective_weight = (
            configured[name] / available_configured_weight
            if available and available_configured_weight > 0.0
            else 0.0
        )
        contribution = (
            normalized * effective_weight
            if normalized is not None
            else None
        )
        if contribution is not None:
            weighted_score += contribution

        components.append(
            CompositeComponent(
                name=name,
                available=available,
                raw_score=float(raw) if raw is not None else None,
                normalized_score=normalized,
                configured_weight=round(configured[name], 6),
                effective_weight=round(effective_weight, 6),
                weighted_contribution=(
                    round(contribution, 3)
                    if contribution is not None
                    else None
                ),
                confidence_pct=(
                    clamp_score(source["confidence_pct"])
                    if source["confidence_pct"] is not None
                    else None
                ),
                source=source["source"],
                explanation=source["explanation"],
            )
        )

    score = (
        round(weighted_score, 1)
        if available_configured_weight > 0.0
        else None
    )
    coverage_pct = round(
        available_configured_weight / total_configured_weight * 100.0,
        1,
    )

    confidence_values = [
        item.confidence_pct
        for item in components
        if item.available and item.confidence_pct is not None
    ]
    confidence_pct = (
        round(sum(confidence_values) / len(confidence_values), 1)
        if confidence_values
        else coverage_pct
    )

    return {
        "score": score,
        "rating": investment_rating(score),
        "coverage_pct": coverage_pct,
        "confidence_pct": confidence_pct,
        "complete": coverage_pct >= 99.999,
        "available_components": len(available_names),
        "total_components": len(COMPONENT_ORDER),
        "components": [item.as_dict() for item in components],
        "weights": {
            name: round(configured[name], 6)
            for name in COMPONENT_ORDER
        },
    }
