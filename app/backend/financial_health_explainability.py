from __future__ import annotations

import sqlite3
from typing import Any

from app.backend.financial_health_score import financial_health_score


SEVERITY_ORDER = {
    "INFO": 0,
    "WARNING": 1,
    "HIGH": 2,
    "CRITICAL": 3,
}


def _flag(
    *,
    code: str,
    severity: str,
    title: str,
    explanation: str,
    source: str,
    value: Any = None,
) -> dict[str, Any]:
    return {
        "code": code,
        "severity": severity,
        "title": title,
        "explanation": explanation,
        "source": source,
        "value": value,
    }


def _append_unique(flags: list[dict[str, Any]], item: dict[str, Any]) -> None:
    if any(existing["code"] == item["code"] for existing in flags):
        return
    flags.append(item)


def _piotroski_flags(result: dict[str, Any], flags: list[dict[str, Any]]) -> None:
    if not result:
        return

    score = result.get("score")
    if score is not None and score <= 2:
        _append_unique(flags, _flag(
            code="WEAK_FINANCIAL_QUALITY",
            severity="HIGH",
            title="Weak financial quality",
            explanation="Piotroski F-Score wynosi 0–2, co wskazuje na słabą jakość fundamentalną.",
            source="PIOTROSKI",
            value=score,
        ))

    for criterion in result.get("criteria") or []:
        code = criterion.get("code")
        passed = criterion.get("passed")
        if code == "F2_CFO_POSITIVE" and passed is False:
            _append_unique(flags, _flag(
                code="NEGATIVE_CASH_FLOW",
                severity="HIGH",
                title="Negative operating cash flow",
                explanation="Przepływy operacyjne nie są dodatnie.",
                source="PIOTROSKI",
                value=criterion.get("value"),
            ))
        if code == "F1_ROA_POSITIVE" and passed is False:
            _append_unique(flags, _flag(
                code="WEAK_PROFITABILITY",
                severity="WARNING",
                title="Weak profitability",
                explanation="ROA nie jest dodatnie.",
                source="PIOTROSKI",
                value=criterion.get("value"),
            ))
        if code == "F5_LEVERAGE_DOWN" and passed is False:
            _append_unique(flags, _flag(
                code="HIGH_LEVERAGE",
                severity="WARNING",
                title="Leverage not improving",
                explanation="Relacja zadłużenia do aktywów nie spadła rok do roku.",
                source="PIOTROSKI",
                value=criterion.get("value"),
            ))


def _altman_flags(result: dict[str, Any], flags: list[dict[str, Any]]) -> None:
    if not result:
        return
    zone = str(result.get("zone") or "").upper()
    if zone == "DISTRESS":
        _append_unique(flags, _flag(
            code="BANKRUPTCY_RISK",
            severity="CRITICAL",
            title="Bankruptcy risk",
            explanation="Altman Z-Score znajduje się w strefie DISTRESS.",
            source="ALTMAN",
            value=result.get("z_score"),
        ))
    elif zone == "GREY":
        _append_unique(flags, _flag(
            code="BANKRUPTCY_WATCH",
            severity="WARNING",
            title="Bankruptcy watch",
            explanation="Altman Z-Score znajduje się w strefie GREY.",
            source="ALTMAN",
            value=result.get("z_score"),
        ))


def _beneish_flags(result: dict[str, Any], flags: list[dict[str, Any]]) -> None:
    if not result:
        return
    risk = str(result.get("risk") or "").upper()
    if risk == "HIGH":
        _append_unique(flags, _flag(
            code="EARNINGS_MANIPULATION_RISK",
            severity="CRITICAL",
            title="Earnings manipulation risk",
            explanation="Beneish M-Score przekracza klasyczny próg sygnałowy.",
            source="BENEISH",
            value=result.get("m_score"),
        ))
    elif risk == "WATCH":
        _append_unique(flags, _flag(
            code="EARNINGS_MANIPULATION_WATCH",
            severity="WARNING",
            title="Earnings manipulation watch",
            explanation="Beneish M-Score jest blisko strefy sygnałowej i wymaga obserwacji.",
            source="BENEISH",
            value=result.get("m_score"),
        ))


def _confidence_flags(score_result: dict[str, Any], flags: list[dict[str, Any]]) -> None:
    confidence = float(score_result.get("confidence_pct") or 0.0)
    source_report = score_result.get("source_report") or {}
    status = str(source_report.get("status") or "").upper()

    if confidence < 50.0:
        _append_unique(flags, _flag(
            code="LOW_DATA_CONFIDENCE",
            severity="HIGH",
            title="Low data confidence",
            explanation="Pokrycie danych dla Financial Health jest niższe niż 50%.",
            source="FINANCIAL_HEALTH",
            value=confidence,
        ))
    elif confidence < 80.0:
        _append_unique(flags, _flag(
            code="LIMITED_DATA_CONFIDENCE",
            severity="WARNING",
            title="Limited data confidence",
            explanation="Pokrycie danych dla Financial Health jest niższe niż 80%.",
            source="FINANCIAL_HEALTH",
            value=confidence,
        ))

    if status in {"PARTIAL", "DEGRADED"}:
        _append_unique(flags, _flag(
            code="MISSING_FINANCIAL_DATA",
            severity="WARNING" if status == "PARTIAL" else "HIGH",
            title="Missing financial data",
            explanation="Raport Financial Health nie jest kompletny dla wszystkich modeli.",
            source="FINANCIAL_HEALTH",
            value=status,
        ))


def _driver(
    *,
    model: str,
    normalized_score: float,
    weight: float,
    contribution: float,
) -> dict[str, Any]:
    return {
        "model": model,
        "normalized_score": round(float(normalized_score), 1),
        "weight": float(weight),
        "weighted_contribution": round(float(contribution), 1),
    }


def financial_health_explainability(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    score_result = financial_health_score(
        connection,
        market=market,
        ticker=ticker,
    )

    components = score_result.get("components") or {}
    drivers: list[dict[str, Any]] = []
    for model in ("PIOTROSKI", "ALTMAN", "BENEISH"):
        component = components.get(model) or {}
        if not component.get("available"):
            continue
        drivers.append(_driver(
            model=model,
            normalized_score=component["normalized_score"],
            weight=component["weight"],
            contribution=component["weighted_contribution"],
        ))

    strongest = max(
        drivers,
        key=lambda item: item["weighted_contribution"],
        default=None,
    )
    weakest = min(
        drivers,
        key=lambda item: item["normalized_score"],
        default=None,
    )

    flags: list[dict[str, Any]] = []
    source_report = score_result.get("source_report") or {}
    models = source_report.get("models") or {}

    piotroski = (models.get("PIOTROSKI") or {}).get("result") or {}
    altman = (models.get("ALTMAN") or {}).get("result") or {}
    beneish = (models.get("BENEISH") or {}).get("result") or {}

    _piotroski_flags(piotroski, flags)
    _altman_flags(altman, flags)
    _beneish_flags(beneish, flags)
    _confidence_flags(score_result, flags)

    flags.sort(
        key=lambda item: (
            -SEVERITY_ORDER.get(item["severity"], 0),
            item["code"],
        )
    )

    positive_drivers = [
        item for item in drivers
        if item["normalized_score"] >= 70.0
    ]
    negative_drivers = [
        item for item in drivers
        if item["normalized_score"] < 50.0
    ]

    summary_parts: list[str] = []
    if score_result.get("score") is not None:
        summary_parts.append(
            f"Financial Health Score {score_result['score']:.1f}/100 "
            f"({score_result['rating']})."
        )
    else:
        summary_parts.append("Financial Health Score jest niedostępny.")

    if strongest is not None:
        summary_parts.append(
            f"Największy pozytywny wkład: {strongest['model']} "
            f"({strongest['weighted_contribution']:.1f} pkt ważonych)."
        )
    if flags:
        summary_parts.append(
            f"Aktywne flagi ryzyka: {len(flags)}."
        )

    return {
        "market": score_result["market"],
        "ticker": score_result["ticker"],
        "score": score_result.get("score"),
        "rating": score_result.get("rating"),
        "confidence_pct": score_result.get("confidence_pct"),
        "complete": score_result.get("complete"),
        "drivers": drivers,
        "positive_drivers": positive_drivers,
        "negative_drivers": negative_drivers,
        "strongest_driver": strongest,
        "weakest_driver": weakest,
        "risk_flags": flags,
        "risk_flag_count": len(flags),
        "highest_severity": (
            flags[0]["severity"] if flags else "INFO"
        ),
        "summary": " ".join(summary_parts),
        "source_score": score_result,
    }
