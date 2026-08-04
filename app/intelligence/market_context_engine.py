"""
Market Context Engine
=====================

Deterministyczny fundament oceny otoczenia rynkowego.

RC1.3.0c.1:
- stabilny model MarketContext,
- klasyfikacja fazy rynku,
- trend, zmienność i środowisko zakupowe,
- brak zależności od internetu, GUI, FastAPI i bazy danych,
- możliwość późniejszego podłączenia GPW, indeksów, VIX i makro.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.intelligence.market_breadth_engine import (
    MarketBreadth,
    MarketBreadthEngine,
)
from app.intelligence.market_regime_engine import (
    MarketRegime,
    MarketRegimeEngine,
)


@dataclass(frozen=True, slots=True)
class MarketContext:
    market_phase: str
    confidence: int
    trend: str
    volatility: str
    buying_environment: str
    summary: str
    source: str = "FOUNDATION"
    benchmark: str = ""
    change_1d_pct: float | None = None
    change_20d_pct: float | None = None
    volatility_pct: float | None = None
    breadth: MarketBreadth | None = None
    regime: MarketRegime | None = None


class MarketContextEngine:
    """Buduje ustandaryzowany kontekst rynku z opcjonalnych danych."""

    def __init__(
        self,
        *,
        breadth_engine: MarketBreadthEngine | None = None,
        regime_engine: MarketRegimeEngine | None = None,
    ) -> None:
        self.breadth_engine = breadth_engine or MarketBreadthEngine()
        self.regime_engine = regime_engine or MarketRegimeEngine()

    VALID_PHASES = {
        "BULLISH",
        "NEUTRAL",
        "BEARISH",
        "STRESSED",
        "UNKNOWN",
    }
    VALID_TRENDS = {
        "UP",
        "SIDEWAYS",
        "DOWN",
        "UNKNOWN",
    }
    VALID_VOLATILITY = {
        "LOW",
        "MEDIUM",
        "HIGH",
        "UNKNOWN",
    }
    VALID_ENVIRONMENTS = {
        "FAVORABLE",
        "SELECTIVE",
        "DEFENSIVE",
        "AVOID",
        "UNKNOWN",
    }

    def build(
        self,
        *,
        benchmark: str = "",
        change_1d_pct: float | None = None,
        change_20d_pct: float | None = None,
        volatility_pct: float | None = None,
        source: str = "FOUNDATION",
        advances: int | None = None,
        declines: int | None = None,
        unchanged: int | None = None,
        above_ma_pct: float | None = None,
        breadth_source: str = "FOUNDATION",
    ) -> MarketContext:
        benchmark_name = str(benchmark or "").strip().upper()
        source_name = str(source or "FOUNDATION").strip().upper()

        one_day = self._optional_float(change_1d_pct)
        twenty_days = self._optional_float(change_20d_pct)
        volatility = self._optional_float(volatility_pct)
        breadth = self.breadth_engine.build(
            advances=advances,
            declines=declines,
            unchanged=unchanged,
            above_ma_pct=above_ma_pct,
            source=breadth_source,
        )

        if (
            one_day is None
            and twenty_days is None
            and volatility is None
        ):
            regime = self.regime_engine.build(
                market_phase="NEUTRAL",
                trend="SIDEWAYS",
                volatility="UNKNOWN",
                buying_environment="SELECTIVE",
                breadth=breadth,
                source="MARKET_CONTEXT",
            )
            return MarketContext(
                market_phase="NEUTRAL",
                confidence=50,
                trend="SIDEWAYS",
                volatility="UNKNOWN",
                buying_environment="SELECTIVE",
                summary=(
                    "Brak pełnych danych rynkowych. "
                    "Nowe zakupy wykonuj selektywnie."
                ),
                source=source_name,
                benchmark=benchmark_name,
                change_1d_pct=None,
                change_20d_pct=None,
                volatility_pct=None,
                breadth=breadth,
                regime=regime,
            )

        trend = self._trend(twenty_days)
        volatility_level = self._volatility(volatility)
        phase = self._phase(
            trend=trend,
            volatility=volatility_level,
            change_1d_pct=one_day,
        )
        environment = self._buying_environment(
            phase=phase,
            volatility=volatility_level,
        )
        confidence = self._confidence(
            one_day=one_day,
            twenty_days=twenty_days,
            volatility=volatility,
        )
        regime = self.regime_engine.build(
            market_phase=phase,
            trend=trend,
            volatility=volatility_level,
            buying_environment=environment,
            breadth=breadth,
            source="MARKET_CONTEXT",
        )

        return MarketContext(
            market_phase=phase,
            confidence=confidence,
            trend=trend,
            volatility=volatility_level,
            buying_environment=environment,
            summary=self._summary(
                phase=phase,
                environment=environment,
                benchmark=benchmark_name,
            ),
            source=source_name,
            benchmark=benchmark_name,
            change_1d_pct=one_day,
            change_20d_pct=twenty_days,
            volatility_pct=volatility,
            breadth=breadth,
            regime=regime,
        )

    @staticmethod
    def _trend(change_20d_pct: float | None) -> str:
        if change_20d_pct is None:
            return "UNKNOWN"
        if change_20d_pct >= 4.0:
            return "UP"
        if change_20d_pct <= -4.0:
            return "DOWN"
        return "SIDEWAYS"

    @staticmethod
    def _volatility(volatility_pct: float | None) -> str:
        if volatility_pct is None:
            return "UNKNOWN"
        if volatility_pct < 15.0:
            return "LOW"
        if volatility_pct < 28.0:
            return "MEDIUM"
        return "HIGH"

    @staticmethod
    def _phase(
        *,
        trend: str,
        volatility: str,
        change_1d_pct: float | None,
    ) -> str:
        if volatility == "HIGH" and (
            trend == "DOWN"
            or (change_1d_pct is not None and change_1d_pct <= -2.5)
        ):
            return "STRESSED"
        if trend == "UP":
            return "BULLISH"
        if trend == "DOWN":
            return "BEARISH"
        if trend in {"SIDEWAYS", "UNKNOWN"}:
            return "NEUTRAL"
        return "UNKNOWN"

    @staticmethod
    def _buying_environment(
        *,
        phase: str,
        volatility: str,
    ) -> str:
        if phase == "STRESSED":
            return "AVOID"
        if phase == "BEARISH":
            return "DEFENSIVE"
        if phase == "BULLISH" and volatility in {"LOW", "MEDIUM"}:
            return "FAVORABLE"
        if phase == "NEUTRAL":
            return "SELECTIVE"
        return "UNKNOWN"

    @staticmethod
    def _confidence(
        *,
        one_day: float | None,
        twenty_days: float | None,
        volatility: float | None,
    ) -> int:
        available = sum(
            value is not None
            for value in (one_day, twenty_days, volatility)
        )
        return {
            0: 50,
            1: 60,
            2: 75,
            3: 90,
        }[available]

    @staticmethod
    def _summary(
        *,
        phase: str,
        environment: str,
        benchmark: str,
    ) -> str:
        market = f" dla {benchmark}" if benchmark else ""
        return {
            "FAVORABLE": (
                f"Otoczenie rynkowe{market} sprzyja zakupom, "
                "ale nadal obowiązują limity ryzyka."
            ),
            "SELECTIVE": (
                f"Otoczenie rynkowe{market} jest neutralne. "
                "Nowe zakupy wykonuj selektywnie."
            ),
            "DEFENSIVE": (
                f"Otoczenie rynkowe{market} jest słabe. "
                "Preferuj działania defensywne i mniejsze transze."
            ),
            "AVOID": (
                f"Otoczenie rynkowe{market} jest napięte. "
                "Wstrzymaj nowe zakupy do czasu stabilizacji."
            ),
            "UNKNOWN": (
                "Brak wystarczających danych do oceny otoczenia rynku."
            ),
        }.get(
            environment,
            f"Faza rynku: {phase}.",
        )

    @staticmethod
    def _optional_float(value: Any) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


market_context_engine = MarketContextEngine()
