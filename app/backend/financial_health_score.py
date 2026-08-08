from __future__ import annotations

import sqlite3
from typing import Any

from app.backend.financial_health_report import financial_health_report


WEIGHTS: dict[str, float] = {
    "PIOTROSKI": 0.40,
    "ALTMAN": 0.30,
    "BENEISH": 0.30,
}


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, float(value)))


def _piotroski_score(model_result: dict[str, Any]) -> float | None:
    """Normalize full or partial Piotroski evidence.

    A complete Piotroski result exposes ``score``.  An incomplete result may
    still expose ``partial_score`` together with ``available_points`` and
    ``coverage_pct``.  In that case we may use the observed partial score as
    evidence, while confidence/complete remain conservative elsewhere.
    """
    raw = model_result.get("score")
    if raw is None:
        raw = model_result.get("partial_score")
    if raw is None:
        return None
    return _clamp(float(raw) / 9.0 * 100.0)


def _altman_score(model_result: dict[str, Any]) -> float | None:
    if not model_result.get("complete"):
        return None

    zone = str(model_result.get("zone") or "").upper()
    if zone == "SAFE":
        return 100.0
    if zone == "GREY":
        return 55.0
    if zone == "DISTRESS":
        return 15.0
    return None


def _beneish_score(model_result: dict[str, Any]) -> float | None:
    if not model_result.get("complete"):
        return None

    risk = str(model_result.get("risk") or "").upper()
    if risk == "LOW":
        return 100.0
    if risk == "WATCH":
        return 55.0
    if risk == "HIGH":
        return 15.0
    return None


def _rating(score: float | None) -> str:
    if score is None:
        return "INCOMPLETE"
    if score >= 85.0:
        return "EXCELLENT"
    if score >= 70.0:
        return "GOOD"
    if score >= 50.0:
        return "WATCH"
    if score >= 30.0:
        return "RISK"
    return "DISTRESS"


def _confidence(report: dict[str, Any]) -> float:
    try:
        coverage = float(report.get("aggregate_coverage_pct") or 0.0)
    except (TypeError, ValueError):
        coverage = 0.0

    total_models = int(report.get("total_models") or 0)
    error_models = int(report.get("error_models") or 0)
    if total_models > 0 and error_models > 0:
        coverage *= max(0.0, 1.0 - error_models / total_models)

    return round(_clamp(coverage), 1)


def financial_health_score(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    report = financial_health_report(
        connection,
        market=market,
        ticker=ticker,
    )

    normalizers = {
        "PIOTROSKI": _piotroski_score,
        "ALTMAN": _altman_score,
        "BENEISH": _beneish_score,
    }

    components: dict[str, dict[str, Any]] = {}
    weighted_sum = 0.0
    available_weight = 0.0

    for name in ("PIOTROSKI", "ALTMAN", "BENEISH"):
        model_entry = report["models"][name]
        model_result = model_entry.get("result")
        normalized = None
        if isinstance(model_result, dict):
            normalized = normalizers[name](model_result)

        weight = WEIGHTS[name]
        available = normalized is not None
        contribution = normalized * weight if available else None

        if available:
            weighted_sum += float(contribution)
            available_weight += weight

        components[name] = {
            "available": available,
            "weight": weight,
            "normalized_score": normalized,
            "weighted_contribution": contribution,
            "model_status": model_entry.get("status"),
        }

    # Re-normalize over available model weights. Missing models reduce
    # confidence, but do not silently count as zero quality.
    score = (
        round(weighted_sum / available_weight, 1)
        if available_weight > 0.0
        else None
    )

    confidence = _confidence(report)

    return {
        "report_version": report.get("report_version"),
        "market": report["market"],
        "ticker": report["ticker"],
        "current_period_end": report.get("current_period_end"),
        "previous_period_end": report.get("previous_period_end"),
        "score": score,
        "rating": _rating(score),
        "confidence_pct": confidence,
        "available_weight": round(available_weight, 2),
        "total_weight": round(sum(WEIGHTS.values()), 2),
        "complete": (
            bool(report.get("complete"))
            if "complete" in report
            else available_weight == sum(WEIGHTS.values())
        ),
        "components": components,
        "warnings": list(report.get("warnings") or []),
        "source_report": report,
    }
