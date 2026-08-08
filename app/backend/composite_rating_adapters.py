from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any, Mapping

from app.backend.composite_rating import (
    composite_rating,
    normalize_percent_score,
    normalize_upside_pct,
)


def _mapping(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, Mapping):
        return dict(value)
    if is_dataclass(value):
        return asdict(value)
    if hasattr(value, "model_dump"):
        return dict(value.model_dump())
    if hasattr(value, "__dict__"):
        return {
            key: item
            for key, item in vars(value).items()
            if not key.startswith("_")
        }
    return {}


def _first(data: Mapping[str, Any], *names: str) -> Any:
    for name in names:
        if name in data and data[name] is not None:
            return data[name]
    return None


def valuation_component(value: Any) -> dict[str, Any] | None:
    """Adapt fair-value / valuation output to Composite Rating 0–100."""
    data = _mapping(value)
    if not data:
        return None

    direct = _first(
        data,
        "score",
        "valuation_score",
        "normalized_score",
    )
    if direct is not None:
        score = normalize_percent_score(float(direct))
    else:
        upside = _first(
            data,
            "upside_pct",
            "potential_pct",
            "margin_of_safety_pct",
        )
        if upside is None:
            fair_value = _first(data, "fair_value", "target_price", "intrinsic_value")
            market_price = _first(data, "market_price", "current_price", "price")
            if fair_value is not None and market_price not in (None, 0):
                upside = (float(fair_value) / float(market_price) - 1.0) * 100.0
        score = normalize_upside_pct(float(upside)) if upside is not None else None

    if score is None:
        return None

    return {
        "score": score,
        "confidence_pct": _first(data, "confidence_pct", "confidence"),
        "source": str(_first(data, "source", "method") or "VALUATION"),
        "explanation": _first(data, "explanation", "summary", "message"),
    }


def financial_health_component(value: Any) -> dict[str, Any] | None:
    """Adapt Financial Health Score/Report output."""
    data = _mapping(value)
    if not data:
        return None
    score = _first(
        data,
        "score",
        "financial_health_score",
        "health_score",
        "total_score",
    )
    if score is None:
        return None
    return {
        "score": normalize_percent_score(float(score)),
        "confidence_pct": _first(data, "confidence_pct", "coverage_pct"),
        "source": str(_first(data, "source") or "FINANCIAL_HEALTH"),
        "explanation": _first(data, "explanation", "summary", "message"),
    }


def growth_component(value: Any) -> dict[str, Any] | None:
    """Adapt Financial Growth output.

    Prefer an existing 0–100 score. If only growth percentages are available,
    average the available revenue / earnings / FCF growth rates and map
    -25..+25 percentage points onto 0..100.
    """
    data = _mapping(value)
    if not data:
        return None

    direct = _first(data, "score", "growth_score", "normalized_score")
    if direct is not None:
        score = normalize_percent_score(float(direct))
    else:
        values = []
        for key in (
            "revenue_growth_pct",
            "revenue_growth",
            "net_income_growth_pct",
            "earnings_growth_pct",
            "earnings_growth",
            "free_cash_flow_growth_pct",
            "fcf_growth_pct",
        ):
            val = data.get(key)
            if val is not None:
                values.append(float(val))
        if not values:
            return None
        avg = sum(values) / len(values)
        score = max(0.0, min(100.0, 50.0 + avg * 2.0))

    return {
        "score": score,
        "confidence_pct": _first(data, "confidence_pct", "coverage_pct"),
        "source": str(_first(data, "source") or "FINANCIAL_GROWTH"),
        "explanation": _first(data, "explanation", "summary", "message"),
    }


def quality_component(
    *,
    piotroski: Any = None,
    altman: Any = None,
    beneish: Any = None,
    ratios: Any = None,
) -> dict[str, Any] | None:
    """Build a conservative Quality component from existing quality engines.

    Piotroski is the primary quantitative input (0..9 -> 0..100).
    Optional ratio score can complement it. Altman/Beneish are preserved in
    the explanation/source metadata here; risk penalties belong to a later
    policy layer so RC1.8.0b does not silently double-count Financial Health.
    """
    p = _mapping(piotroski)
    r = _mapping(ratios)
    scores: list[float] = []
    sources: list[str] = []

    f_score = _first(p, "f_score", "score", "piotroski_score")
    if f_score is not None:
        value = float(f_score)
        if value <= 9.0:
            scores.append(max(0.0, min(100.0, value / 9.0 * 100.0)))
        else:
            scores.append(normalize_percent_score(value))
        sources.append("PIOTROSKI")

    ratio_score = _first(r, "quality_score", "score", "normalized_score")
    if ratio_score is not None:
        scores.append(normalize_percent_score(float(ratio_score)))
        sources.append("RATIOS")

    if not scores:
        return None

    a = _mapping(altman)
    b = _mapping(beneish)
    notes = []
    if a:
        altman_label = _first(a, "zone", "risk", "classification", "rating")
        if altman_label is not None:
            notes.append(f"Altman: {altman_label}")
    if b:
        beneish_label = _first(b, "risk", "classification", "rating", "is_manipulator")
        if beneish_label is not None:
            notes.append(f"Beneish: {beneish_label}")

    return {
        "score": round(sum(scores) / len(scores), 3),
        "confidence_pct": round(len(scores) / 2.0 * 100.0, 1),
        "source": "+".join(sources),
        "explanation": "; ".join(notes) if notes else None,
    }


def composite_rating_from_engines(
    *,
    valuation: Any = None,
    financial_health: Any = None,
    growth: Any = None,
    piotroski: Any = None,
    altman: Any = None,
    beneish: Any = None,
    ratios: Any = None,
    weights: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Adapt real engine payloads and calculate Composite Rating."""
    return composite_rating(
        valuation=valuation_component(valuation),
        financial_health=financial_health_component(financial_health),
        growth=growth_component(growth),
        quality=quality_component(
            piotroski=piotroski,
            altman=altman,
            beneish=beneish,
            ratios=ratios,
        ),
        weights=weights,
    )
