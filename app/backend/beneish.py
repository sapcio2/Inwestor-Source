from __future__ import annotations

import sqlite3
from typing import Any

from app.backend.beneish_foundation import beneish_components


INTERCEPT = -4.84
COEFFICIENTS: dict[str, float] = {
    "DSRI": 0.920,
    "GMI": 0.528,
    "AQI": 0.404,
    "SGI": 0.892,
    "DEPI": 0.115,
    "SGAI": -0.172,
    "LVGI": -0.327,
    "TATA": 4.679,
}
MANIPULATION_THRESHOLD = -1.78


def _risk_class(m_score: float | None) -> str:
    if m_score is None:
        return "INCOMPLETE"
    if m_score > MANIPULATION_THRESHOLD:
        return "HIGH"
    if m_score > -2.22:
        return "WATCH"
    return "LOW"


def _interpretation(risk: str) -> str:
    return {
        "HIGH": (
            "M-Score przekracza klasyczny próg -1.78; model wskazuje "
            "podwyższone ryzyko manipulacji wynikami."
        ),
        "WATCH": (
            "M-Score pozostaje poniżej progu -1.78, ale jest blisko strefy "
            "sygnałowej; wynik wymaga obserwacji."
        ),
        "LOW": (
            "M-Score jest wyraźnie poniżej klasycznego progu -1.78; "
            "model nie wskazuje podwyższonego ryzyka manipulacji."
        ),
        "INCOMPLETE": (
            "Brak kompletu ośmiu indeksów; końcowy Beneish M-Score "
            "nie jest wyliczany."
        ),
    }[risk]


def beneish_m_score(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    foundation = beneish_components(connection, market=market, ticker=ticker)
    by_code = {item["code"]: item for item in foundation.get("components") or []}

    breakdown: list[dict[str, Any]] = []
    total = INTERCEPT
    complete = True

    for code in ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "TATA", "LVGI"):
        component = by_code.get(code) or {}
        value = component.get("value")
        available = bool(component.get("available")) and value is not None
        coefficient = COEFFICIENTS[code]
        contribution = float(value) * coefficient if available else None
        if not available:
            complete = False
        else:
            total += contribution

        breakdown.append({
            "code": code,
            "label": component.get("label") or code,
            "available": available,
            "value": value,
            "coefficient": coefficient,
            "contribution": contribution,
            "explanation": component.get("explanation") or "",
        })

    m_score = total if complete else None
    risk = _risk_class(m_score)
    warnings = list(foundation.get("warnings") or [])
    if not complete:
        missing = [item["code"] for item in breakdown if not item["available"]]
        warnings.append(
            "Beneish M-Score nie jest kompletny; brak danych dla: "
            + ", ".join(missing) + "."
        )

    available_components = sum(1 for item in breakdown if item["available"])
    return {
        "market": foundation["market"],
        "ticker": foundation["ticker"],
        "current_period_end": foundation.get("current_period_end"),
        "previous_period_end": foundation.get("previous_period_end"),
        "model_variant": "BENEISH_8_VARIABLE",
        "intercept": INTERCEPT,
        "threshold": MANIPULATION_THRESHOLD,
        "m_score": m_score,
        "risk": risk,
        "interpretation": _interpretation(risk),
        "complete": complete,
        "available_components": available_components,
        "max_components": 8,
        "coverage_pct": round(available_components / 8.0 * 100.0, 1),
        "breakdown": breakdown,
        "warnings": warnings,
    }
