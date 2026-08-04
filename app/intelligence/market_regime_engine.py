"""
Market Regime Engine
====================

RC1.3.0d.3:
- syntetyczna klasyfikacja reżimu rynku,
- łączenie trendu, zmienności, fazy rynku i Market Breadth,
- deterministyczne zasady bez zależności od internetu, GUI i bazy.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class MarketRegime:
    regime: str
    confidence: int
    summary: str
    recommended_exposure_pct: int
    position_size_pct: int
    cash_target_min_pct: int
    cash_target_max_pct: int
    buy_policy: str
    risk_multiplier: float
    source: str = "ENGINE"


class MarketRegimeEngine:
    VALID_REGIMES = {
        "STRONG_BULL",
        "HEALTHY_BULL",
        "NARROW_BULL",
        "SIDEWAYS",
        "DISTRIBUTION",
        "CORRECTION",
        "PANIC",
        "UNKNOWN",
    }

    def build(
        self,
        *,
        market_phase: str = "UNKNOWN",
        trend: str = "UNKNOWN",
        volatility: str = "UNKNOWN",
        buying_environment: str = "UNKNOWN",
        breadth: Any | None = None,
        source: str = "ENGINE",
    ) -> MarketRegime:
        phase = self._text(market_phase)
        trend_name = self._text(trend)
        volatility_name = self._text(volatility)
        environment = self._text(buying_environment)
        breadth_state = self._text(
            self._read(breadth, "state", default="UNKNOWN")
        )
        source_name = self._text(source) or "ENGINE"

        regime = self._classify(
            phase=phase,
            trend=trend_name,
            volatility=volatility_name,
            environment=environment,
            breadth_state=breadth_state,
        )
        confidence = self._confidence(
            phase=phase,
            trend=trend_name,
            volatility=volatility_name,
            environment=environment,
            breadth_state=breadth_state,
        )
        policy = self._policy(regime)

        return MarketRegime(
            regime=regime,
            confidence=confidence,
            summary=self._summary(regime),
            recommended_exposure_pct=policy["exposure"],
            position_size_pct=policy["position_size"],
            cash_target_min_pct=policy["cash_min"],
            cash_target_max_pct=policy["cash_max"],
            buy_policy=policy["buy_policy"],
            risk_multiplier=policy["risk_multiplier"],
            source=source_name,
        )

    @classmethod
    def _classify(
        cls,
        *,
        phase: str,
        trend: str,
        volatility: str,
        environment: str,
        breadth_state: str,
    ) -> str:
        if (
            phase == "STRESSED"
            or (
                volatility == "HIGH"
                and breadth_state == "BROAD_WEAKNESS"
            )
        ):
            return "PANIC"

        if phase == "BEARISH" and breadth_state == "BROAD_WEAKNESS":
            return "CORRECTION"

        if (
            phase == "BULLISH"
            and trend == "UP"
            and volatility == "LOW"
            and breadth_state == "BROAD_STRENGTH"
        ):
            return "STRONG_BULL"

        if (
            phase == "BULLISH"
            and trend == "UP"
            and breadth_state in {"BROAD_STRENGTH", "MIXED"}
            and volatility in {"LOW", "MEDIUM"}
        ):
            return "HEALTHY_BULL"

        if (
            phase == "BULLISH"
            and trend == "UP"
            and breadth_state == "NARROW_STRENGTH"
        ):
            return "NARROW_BULL"

        if (
            trend == "SIDEWAYS"
            and breadth_state == "BROAD_WEAKNESS"
        ):
            return "DISTRIBUTION"

        if phase == "BEARISH":
            return "CORRECTION"

        if (
            phase == "NEUTRAL"
            or environment == "SELECTIVE"
            or trend == "SIDEWAYS"
        ):
            return "SIDEWAYS"

        if (
            phase == "UNKNOWN"
            and trend == "UNKNOWN"
            and volatility == "UNKNOWN"
            and breadth_state == "UNKNOWN"
        ):
            return "UNKNOWN"

        return "SIDEWAYS"

    @staticmethod
    def _confidence(
        *,
        phase: str,
        trend: str,
        volatility: str,
        environment: str,
        breadth_state: str,
    ) -> int:
        available = sum(
            value != "UNKNOWN"
            for value in (
                phase,
                trend,
                volatility,
                environment,
                breadth_state,
            )
        )
        return {
            0: 40,
            1: 55,
            2: 65,
            3: 75,
            4: 85,
            5: 95,
        }[available]

    @staticmethod
    def _policy(regime: str) -> dict[str, Any]:
        return {
            "STRONG_BULL": {
                "exposure": 90,
                "position_size": 100,
                "cash_min": 10,
                "cash_max": 20,
                "buy_policy": (
                    "Realizuj najlepsze gotowe plany przy standardowych "
                    "limitach ryzyka."
                ),
                "risk_multiplier": 1.00,
            },
            "HEALTHY_BULL": {
                "exposure": 80,
                "position_size": 90,
                "cash_min": 15,
                "cash_max": 25,
                "buy_policy": (
                    "Kupuj selektywnie, preferując spółki o wysokiej jakości "
                    "i gotowym planie wejścia."
                ),
                "risk_multiplier": 0.90,
            },
            "NARROW_BULL": {
                "exposure": 65,
                "position_size": 70,
                "cash_min": 20,
                "cash_max": 30,
                "buy_policy": (
                    "Ogranicz liczbę nowych pozycji i wymagaj potwierdzenia "
                    "siły spółki."
                ),
                "risk_multiplier": 0.75,
            },
            "SIDEWAYS": {
                "exposure": 55,
                "position_size": 60,
                "cash_min": 25,
                "cash_max": 35,
                "buy_policy": (
                    "Kupuj tylko wyraźnie niedowartościowane spółki i "
                    "realizuj zakupy etapami."
                ),
                "risk_multiplier": 0.65,
            },
            "DISTRIBUTION": {
                "exposure": 40,
                "position_size": 45,
                "cash_min": 35,
                "cash_max": 50,
                "buy_policy": (
                    "Ogranicz nowe zakupy; priorytetem jest ochrona kapitału "
                    "i obserwacja słabnącej szerokości rynku."
                ),
                "risk_multiplier": 0.50,
            },
            "CORRECTION": {
                "exposure": 30,
                "position_size": 35,
                "cash_min": 45,
                "cash_max": 60,
                "buy_policy": (
                    "Nowe zakupy wykonuj wyłącznie małymi transzami i tylko "
                    "dla wyjątkowo mocnych okazji."
                ),
                "risk_multiplier": 0.35,
            },
            "PANIC": {
                "exposure": 20,
                "position_size": 20,
                "cash_min": 60,
                "cash_max": 80,
                "buy_policy": (
                    "Wstrzymaj standardowe zakupy; chroń gotówkę i "
                    "dopuszczaj jedynie wyjątkowe sytuacje."
                ),
                "risk_multiplier": 0.20,
            },
            "UNKNOWN": {
                "exposure": 50,
                "position_size": 50,
                "cash_min": 25,
                "cash_max": 40,
                "buy_policy": (
                    "Brak pełnego obrazu rynku. Zachowaj umiarkowaną "
                    "ekspozycję i standardowe limity bezpieczeństwa."
                ),
                "risk_multiplier": 0.60,
            },
        }[regime]

    @staticmethod
    def _summary(regime: str) -> str:
        return {
            "STRONG_BULL": (
                "Silny rynek byka: trend wzrostowy jest szeroko potwierdzony "
                "i zmienność pozostaje niska."
            ),
            "HEALTHY_BULL": (
                "Zdrowy rynek byka: trend jest wzrostowy, a warunki nadal "
                "sprzyjają selektywnym zakupom."
            ),
            "NARROW_BULL": (
                "Wąski rynek byka: indeks rośnie, ale siła nie obejmuje "
                "większości spółek."
            ),
            "SIDEWAYS": (
                "Rynek boczny: brak wyraźnej przewagi kupujących lub "
                "sprzedających."
            ),
            "DISTRIBUTION": (
                "Dystrybucja: indeks pozostaje stabilny, ale szerokość "
                "rynku wyraźnie słabnie."
            ),
            "CORRECTION": (
                "Korekta: trend i szerokość rynku są słabe, dlatego "
                "priorytetem jest ograniczenie ryzyka."
            ),
            "PANIC": (
                "Panika rynkowa: wysoka zmienność i szeroka słabość "
                "wymagają ochrony gotówki."
            ),
            "UNKNOWN": (
                "Brak wystarczających danych do wiarygodnej klasyfikacji "
                "reżimu rynku."
            ),
        }[regime]

    @staticmethod
    def _read(value: Any, name: str, default: Any = None) -> Any:
        if isinstance(value, dict):
            return value.get(name, default)
        if value is not None and hasattr(value, name):
            return getattr(value, name)
        return default

    @staticmethod
    def _text(value: Any) -> str:
        return str(value or "UNKNOWN").strip().upper()


market_regime_engine = MarketRegimeEngine()
