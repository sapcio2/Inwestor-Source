from __future__ import annotations

from typing import Any


LEVEL_LABELS = {
    "VERY_HIGH": "BARDZO WYSOKI",
    "HIGH": "WYSOKI",
    "MODERATE": "UMIARKOWANY",
    "LOW": "NISKI",
    "INSUFFICIENT": "NIEWYSTARCZAJĄCE DANE",
}


def _number(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _label(level: str) -> str:
    return LEVEL_LABELS.get(level, level)


def _potential_level(median: float, positive: float) -> str:
    if median >= 30.0 and positive >= 75.0:
        return "VERY_HIGH"
    if median >= 15.0 and positive >= 65.0:
        return "HIGH"
    if median >= 5.0 and positive >= 55.0:
        return "MODERATE"
    return "LOW"


def _risk_level(*, p10: float, worst_return: float, worst_drawdown: float) -> str:
    if worst_drawdown <= -55.0 or worst_return <= -50.0:
        return "VERY_HIGH"
    if worst_drawdown <= -40.0 or worst_return <= -35.0:
        return "HIGH"
    if worst_drawdown <= -25.0 or p10 <= -15.0:
        return "MODERATE"
    return "LOW"


def _repeatability_level(positive: float) -> str:
    if positive >= 75.0:
        return "HIGH"
    if positive >= 60.0:
        return "MODERATE"
    return "LOW"


def interpret_historical_scenario(
    scenario: dict[str, Any] | None,
) -> dict[str, Any]:
    scenario = dict(scenario or {})
    if str(scenario.get("status") or "").upper() != "OK":
        return {
            "status": "INSUFFICIENT_HISTORY",
            "potential_level": "INSUFFICIENT",
            "potential_label": _label("INSUFFICIENT"),
            "risk_level": "INSUFFICIENT",
            "risk_label": _label("INSUFFICIENT"),
            "repeatability_level": "INSUFFICIENT",
            "repeatability_label": _label("INSUFFICIENT"),
            "profile": "Brak wystarczających danych do interpretacji.",
            "headline": "Historia jest zbyt krótka do stabilnej interpretacji",
            "summary": (
                "Silnik nie ma wystarczającej liczby pełnych okien, aby "
                "klasyfikować potencjał i ryzyko."
            ),
            "cautions": ["Nie należy wyciągać wniosków z niepełnej historii."],
        }

    stats = scenario.get("return_stats") or {}
    drawdown = scenario.get("drawdown_stats") or {}

    median = _number(stats.get("median_pct"))
    p10 = _number(stats.get("p10_pct"))
    positive = _number(stats.get("positive_windows_pct"))
    worst_return = _number(stats.get("worst_pct"))
    worst_drawdown = _number(drawdown.get("worst_max_drawdown_pct"))

    required = (median, p10, positive, worst_return, worst_drawdown)
    if any(value is None for value in required):
        return {
            "status": "INSUFFICIENT_HISTORY",
            "potential_level": "INSUFFICIENT",
            "potential_label": _label("INSUFFICIENT"),
            "risk_level": "INSUFFICIENT",
            "risk_label": _label("INSUFFICIENT"),
            "repeatability_level": "INSUFFICIENT",
            "repeatability_label": _label("INSUFFICIENT"),
            "profile": "Brak kompletu statystyk do interpretacji.",
            "headline": "Brakuje części danych historycznych",
            "summary": (
                "Scenariusz istnieje, ale nie zawiera wszystkich statystyk "
                "potrzebnych do stabilnej klasyfikacji."
            ),
            "cautions": [
                "Interpretacja nie zastępuje pełnych statystyk scenariusza."
            ],
        }

    potential_level = _potential_level(median, positive)
    risk_level = _risk_level(
        p10=p10,
        worst_return=worst_return,
        worst_drawdown=worst_drawdown,
    )
    repeatability_level = _repeatability_level(positive)

    horizon = int(_number(scenario.get("horizon_months")) or 0)
    ticker = str(scenario.get("ticker") or "").strip().upper() or "Instrument"

    risk_adjective = {
        "VERY_HIGH": "bardzo wysokie",
        "HIGH": "wysokie",
        "MODERATE": "umiarkowane",
        "LOW": "niskie",
        "INSUFFICIENT": "niewystarczające",
    }.get(risk_level, _label(risk_level).lower())

    headline = (
        f"{ticker}: {_label(potential_level).lower()} potencjał historyczny / "
        f"{risk_adjective} ryzyko historyczne"
    )

    summary = (
        f"W analizowanych okresach {horizon}-miesięcznych "
        f"{positive:.1f}% okien kończyło się dodatnim wynikiem. "
        f"Mediana wyniku wyniosła {median:+.1f}%, a słaby scenariusz P10 "
        f"{p10:+.1f}%. Najgorszy wynik końcowy wyniósł "
        f"{worst_return:+.1f}%, a największe obsunięcie po drodze "
        f"{worst_drawdown:.1f}%."
    )

    cautions = [
        "To interpretacja statystyki historycznej, nie prognoza ceny.",
        "Nakładające się okna nie są niezależnymi obserwacjami.",
        "Wynik silnie zależy od charakteru badanego okresu historycznego.",
    ]
    if risk_level == "VERY_HIGH":
        cautions.insert(
            0,
            "Historycznie instrument wymagał akceptacji bardzo dużych obsunięć.",
        )
    elif risk_level == "HIGH":
        cautions.insert(
            0,
            "Historycznie instrument doświadczał dużych obsunięć.",
        )

    return {
        "status": "OK",
        "potential_level": potential_level,
        "potential_label": _label(potential_level),
        "risk_level": risk_level,
        "risk_label": _label(risk_level),
        "repeatability_level": repeatability_level,
        "repeatability_label": _label(repeatability_level),
        "positive_windows_pct": round(positive, 2),
        "median_pct": round(median, 2),
        "p10_pct": round(p10, 2),
        "worst_pct": round(worst_return, 2),
        "worst_drawdown_pct": round(worst_drawdown, 2),
        "profile": (
            f"{_label(potential_level).lower()} potencjał / "
            f"{risk_adjective} ryzyko"
        ),
        "headline": headline,
        "summary": summary,
        "cautions": cautions,
        "decision_signal": None,
        "disclaimer": (
            "Interpretacja opisuje wyłącznie zachowanie historyczne i nie jest "
            "rekomendacją kupna ani sprzedaży."
        ),
    }
