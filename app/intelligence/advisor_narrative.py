"""
Natural-language narrative for Portfolio AI Advisor.

The module is deterministic and uses only verified advisor
and Portfolio Health data. It does not call an external LLM.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class AdvisorNarrative:
    headline: str
    summary: str


def build_advisor_narrative(
    *,
    strategy: Any | None,
    opportunity: Any | None,
    risk: Any | None,
    portfolio_health: Any | None,
    market_context: Any | None = None,
) -> AdvisorNarrative:
    if strategy is None:
        return AdvisorNarrative(
            headline="Brak pilnych działań",
            summary=(
                "System nie wykrył obecnie działania wymagającego "
                "natychmiastowej reakcji."
            ),
        )

    headline = _text(_read(strategy, "title", default=""))
    if not headline:
        headline = "Brak pilnych działań"

    parts = [
        _health_phrase(portfolio_health),
        _market_phrase(market_context, strategy),
        _breadth_phrase(market_context, strategy),
        _regime_phrase(market_context, strategy),
        _sentence(_read(strategy, "summary", "action", default="")),
        _opportunity_phrase(opportunity),
        _risk_phrase(risk, strategy),
    ]
    summary = " ".join(
        _deduplicate_sentences([part for part in parts if part])
    )

    if not summary:
        summary = (
            _sentence(_read(strategy, "reason", default=""))
            or "Strategia została zbudowana na podstawie aktualnego stanu portfela."
        )

    return AdvisorNarrative(headline=headline, summary=summary)


def _health_phrase(portfolio_health: Any | None) -> str:
    if portfolio_health is None:
        return ""

    overall = _number(_read(portfolio_health, "overall_score", default=None))
    risk_level = _text(
        _read(portfolio_health, "risk_level", default="")
    ).upper()
    cash_pct = _number(_read(portfolio_health, "cash_pct", default=None))

    if cash_pct is not None and cash_pct < 2.0:
        return (
            "Portfel pozostaje operacyjnie ograniczony, ponieważ "
            f"wolna gotówka stanowi jedynie {cash_pct:.2f}% jego wartości."
        )

    if risk_level == "HIGH":
        return (
            "Łączny poziom ryzyka portfela jest wysoki i wymaga "
            "ostrożności przed kolejną decyzją."
        )

    if overall is not None:
        if overall >= 75:
            return (
                f"Kondycja portfela jest dobra ({overall:.0f}/100), "
                "ale priorytety zarządzania ryzykiem nadal obowiązują."
            )
        if overall >= 55:
            return (
                f"Kondycja portfela jest umiarkowana ({overall:.0f}/100) "
                "i wymaga selektywnego podejścia do nowych działań."
            )
        return (
            f"Kondycja portfela jest osłabiona ({overall:.0f}/100), "
            "dlatego pierwszeństwo mają działania ochronne."
        )

    return ""


def _market_phrase(
    market_context: Any | None,
    strategy: Any | None,
) -> str:
    if market_context is None:
        return ""

    strategy_code = _text(
        _read(strategy, "source_code", default="")
    )
    if strategy_code.startswith("STRATEGY_MARKET_"):
        return ""

    environment = _text(
        _read(
            market_context,
            "buying_environment",
            default="UNKNOWN",
        )
    ).upper()
    summary = _sentence(
        _read(market_context, "summary", default="")
    )

    if environment in {
        "FAVORABLE",
        "SELECTIVE",
        "DEFENSIVE",
        "AVOID",
    }:
        return summary

    return ""


def _breadth_phrase(
    market_context: Any | None,
    strategy: Any | None,
) -> str:
    breadth = _read(market_context, "breadth", default=None)
    if breadth is None:
        return ""

    strategy_code = _text(
        _read(strategy, "source_code", default="")
    )
    if strategy_code.startswith(
        "STRATEGY_MARKET_BREADTH_"
    ):
        return ""

    state = _text(
        _read(breadth, "state", default="UNKNOWN")
    ).upper()

    if state == "BROAD_STRENGTH":
        return (
            "Szerokość rynku potwierdza siłę obecnego trendu, "
            "dlatego najlepsze okazje otrzymują wyższy priorytet."
        )
    if state == "NARROW_STRENGTH":
        return (
            "Wzrost rynku jest wąski, dlatego nowe zakupy "
            "wymagają większej selektywności."
        )
    if state == "BROAD_WEAKNESS":
        return (
            "Większość rynku pozostaje słaba, dlatego atrakcyjne "
            "wyceny nie uzasadniają zwiększania wielkości transz."
        )
    return ""


def _regime_phrase(
    market_context: Any | None,
    strategy: Any | None,
) -> str:
    regime = _read(market_context, "regime", default=None)
    if regime is None:
        return ""

    strategy_code = _text(
        _read(strategy, "source_code", default="")
    )
    if strategy_code.startswith("STRATEGY_MARKET_REGIME_"):
        return ""

    regime_name = _text(
        _read(regime, "regime", default="UNKNOWN")
    ).upper()
    position_size = _number(
        _read(regime, "position_size_pct", default=None)
    )
    exposure = _number(
        _read(regime, "recommended_exposure_pct", default=None)
    )
    cash_min = _number(
        _read(regime, "cash_target_min_pct", default=None)
    )
    cash_max = _number(
        _read(regime, "cash_target_max_pct", default=None)
    )

    if (
        position_size is None
        or exposure is None
        or cash_min is None
        or cash_max is None
    ):
        return ""

    if regime_name in {"STRONG_BULL", "HEALTHY_BULL"}:
        return (
            f"Reżim {regime_name} pozwala wykorzystać około "
            f"{position_size:.0f}% standardowej transzy przy zalecanej "
            f"ekspozycji {exposure:.0f}%."
        )

    if regime_name in {
        "NARROW_BULL",
        "SIDEWAYS",
        "DISTRIBUTION",
        "CORRECTION",
    }:
        return (
            f"Reżim {regime_name} ogranicza nową transzę do około "
            f"{position_size:.0f}% i sugeruje utrzymanie gotówki "
            f"w przedziale {cash_min:.0f}–{cash_max:.0f}%."
        )

    if regime_name == "PANIC":
        return (
            "Reżim PANIC wstrzymuje standardowe zakupy; priorytetem "
            f"jest ochrona gotówki na poziomie {cash_min:.0f}–"
            f"{cash_max:.0f}%."
        )

    if regime_name == "UNKNOWN":
        return (
            f"Brak pełnego obrazu rynku ogranicza nową transzę do "
            f"około {position_size:.0f}%."
        )

    return ""


def _opportunity_phrase(opportunity: Any | None) -> str:
    if opportunity is None:
        return ""

    ticker = _text(_read(opportunity, "affected_ticker", default=""))
    blocker = _text(_read(opportunity, "blocking_issue", default=""))

    if ticker and blocker:
        return (
            f"Najlepszą okazją pozostaje {ticker}, jednak realizację "
            "należy odłożyć do czasu usunięcia wskazanej blokady."
        )
    if ticker:
        return (
            f"Najlepszą aktualną okazją jest {ticker}; decyzję należy "
            "realizować wyłącznie zgodnie z gotowym planem wejścia."
        )
    return ""


def _risk_phrase(risk: Any | None, strategy: Any | None) -> str:
    if risk is None:
        return ""

    risk_code = _text(_read(risk, "source_code", default=""))
    strategy_code = _text(
        _read(strategy, "source_code", default="")
    ).removeprefix("STRATEGY_")

    covered_risks = {
        "BUILD_CASH_BUFFER": {"LOW_CASH"},
        "REDUCE_PORTFOLIO_RISK": {"HIGH_PORTFOLIO_RISK"},
        "REDUCE_CONCENTRATION": {"CONCENTRATED_POSITION"},
        "COMPLETE_SECTOR_DATA": {"SECTOR_DATA_MISSING"},
        "DIVERSIFY_SECTORS": {"SECTOR_CONCENTRATION"},
        "DIVERSIFY_MARKETS": {"MARKET_CONCENTRATION"},
        "DIVERSIFY_CURRENCIES": {"CURRENCY_CONCENTRATION"},
    }

    if risk_code and (
        risk_code == strategy_code
        or risk_code in covered_risks.get(strategy_code, set())
    ):
        return ""

    risk_summary = _sentence(
        _read(risk, "summary", "reason", default="")
    )
    if not risk_summary:
        return ""

    return (
        "Największym ryzykiem pozostaje: "
        f"{risk_summary[0].lower()}{risk_summary[1:]}"
    )


def _deduplicate_sentences(parts: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for part in parts:
        normalized = " ".join(part.lower().split()).rstrip(".")
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(_sentence(part))
    return result


def _sentence(value: Any) -> str:
    text = _text(value)
    if not text:
        return ""
    return text if text.endswith((".", "!", "?")) else f"{text}."


def _read(value: Any, *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(value, dict) and name in value:
            return value[name]
        if value is not None and hasattr(value, name):
            return getattr(value, name)
    return default


def _text(value: Any) -> str:
    return str(value or "").strip()


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
