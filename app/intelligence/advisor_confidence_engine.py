"""
Advisor Confidence Engine
=========================

RC1.3.0e.2c.1:
- deterministyczna ocena pewności rekomendacji AI Advisor,
- wynik 0–100,
- poziom VERY_LOW / LOW / MEDIUM / HIGH / VERY_HIGH,
- czynniki wzmacniające i osłabiające pewność,
- brak zależności od GUI, FastAPI i bazy danych.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class AdvisorConfidenceFactor:
    code: str
    label: str
    impact: int
    direction: str
    detail: str


@dataclass(frozen=True, slots=True)
class AdvisorConfidence:
    score: int
    level: str
    summary: str
    positive_factors: tuple[AdvisorConfidenceFactor, ...]
    negative_factors: tuple[AdvisorConfidenceFactor, ...]
    components: tuple[AdvisorConfidenceFactor, ...]


class AdvisorConfidenceEngine:
    """Wylicza pewność decyzji z istniejących modułów inteligencji."""

    def build(
        self,
        *,
        primary: Any | None,
        opportunity: Any | None,
        portfolio_health: Any | None,
        market_context: Any | None,
        transaction_sizing: Any | None,
    ) -> AdvisorConfidence:
        components = (
            self._decision_component(primary, opportunity),
            self._regime_component(market_context),
            self._breadth_component(market_context),
            self._health_component(portfolio_health),
            self._sizing_component(transaction_sizing),
            self._data_quality_component(
                primary=primary,
                opportunity=opportunity,
                portfolio_health=portfolio_health,
                market_context=market_context,
                transaction_sizing=transaction_sizing,
            ),
        )

        score = max(
            0,
            min(100, sum(component.impact for component in components)),
        )
        level = self._level(score)

        positive = tuple(
            component
            for component in components
            if component.direction == "POSITIVE"
        )
        negative = tuple(
            component
            for component in components
            if component.direction == "NEGATIVE"
        )

        if score >= 80:
            summary = (
                "Decyzja jest dobrze potwierdzona przez dostępne dane."
            )
        elif score >= 60:
            summary = (
                "Decyzja ma solidne podstawy, ale wymaga zachowania dyscypliny."
            )
        elif score >= 40:
            summary = (
                "Pewność decyzji jest umiarkowana; część sygnałów pozostaje mieszana."
            )
        else:
            summary = (
                "Pewność decyzji jest niska z powodu braków danych lub niespójnych sygnałów."
            )

        return AdvisorConfidence(
            score=score,
            level=level,
            summary=summary,
            positive_factors=positive,
            negative_factors=negative,
            components=components,
        )

    def _decision_component(
        self,
        primary: Any | None,
        opportunity: Any | None,
    ) -> AdvisorConfidenceFactor:
        source = opportunity or primary
        confidence = self._int(
            self._read(source, "confidence", default=0)
        )
        priority = self._int(
            self._read(source, "priority", default=0)
        )
        raw = round((confidence * 0.7 + priority * 0.3) * 0.35)
        impact = max(0, min(35, raw))
        return self._factor(
            code="DECISION",
            label="Decision Engine",
            impact=impact,
            max_impact=35,
            detail=(
                f"Pewność rekomendacji {confidence}%, "
                f"priorytet {priority}/100."
            ),
        )

    def _regime_component(
        self,
        market_context: Any | None,
    ) -> AdvisorConfidenceFactor:
        regime = self._read(market_context, "regime", default=None)
        confidence = self._int(
            self._read(regime, "confidence", default=0)
        )
        name = str(
            self._read(regime, "regime", default="UNKNOWN") or "UNKNOWN"
        ).upper()
        base = round(confidence * 0.20)
        if name in {"PANIC", "DISTRIBUTION"}:
            base = max(0, base - 6)
        elif name == "UNKNOWN":
            base = 0
        return self._factor(
            code="MARKET_REGIME",
            label="Market Regime",
            impact=max(0, min(20, base)),
            max_impact=20,
            detail=f"Reżim {name}, pewność {confidence}%.",
        )

    def _breadth_component(
        self,
        market_context: Any | None,
    ) -> AdvisorConfidenceFactor:
        breadth = self._read(market_context, "breadth", default=None)
        confidence = self._int(
            self._read(breadth, "confidence", default=0)
        )
        state = str(
            self._read(breadth, "state", default="UNKNOWN") or "UNKNOWN"
        ).upper()
        base = round(confidence * 0.15)
        if state == "BROAD_STRENGTH":
            base = min(15, base + 2)
        elif state in {"BROAD_WEAKNESS", "UNKNOWN"}:
            base = max(0, base - 4)
        return self._factor(
            code="MARKET_BREADTH",
            label="Market Breadth",
            impact=max(0, min(15, base)),
            max_impact=15,
            detail=f"Szerokość rynku {state}, pewność {confidence}%.",
        )

    def _health_component(
        self,
        portfolio_health: Any | None,
    ) -> AdvisorConfidenceFactor:
        score = self._int(
            self._read(portfolio_health, "overall_score", default=0)
        )
        risk = str(
            self._read(
                portfolio_health,
                "risk_level",
                default="UNKNOWN",
            )
            or "UNKNOWN"
        ).upper()
        base = round(score * 0.15)
        if risk == "HIGH":
            base = max(0, base - 5)
        elif risk == "LOW":
            base = min(15, base + 1)
        return self._factor(
            code="PORTFOLIO_HEALTH",
            label="Portfolio Health",
            impact=max(0, min(15, base)),
            max_impact=15,
            detail=f"Kondycja {score}/100, ryzyko {risk}.",
        )

    def _sizing_component(
        self,
        transaction_sizing: Any | None,
    ) -> AdvisorConfidenceFactor:
        status = str(
            self._read(
                transaction_sizing,
                "status",
                default="INSUFFICIENT_DATA",
            )
            or "INSUFFICIENT_DATA"
        ).upper()
        impacts = {
            "READY": 10,
            "REDUCED": 8,
            "WATCH": 6,
            "BLOCKED": 4,
            "INSUFFICIENT_DATA": 0,
        }
        impact = impacts.get(status, 0)
        return self._factor(
            code="TRANSACTION_SIZING",
            label="Transaction Sizing",
            impact=impact,
            max_impact=10,
            detail=f"Status wielkości transakcji: {status}.",
        )

    def _data_quality_component(
        self,
        *,
        primary: Any | None,
        opportunity: Any | None,
        portfolio_health: Any | None,
        market_context: Any | None,
        transaction_sizing: Any | None,
    ) -> AdvisorConfidenceFactor:
        available = sum(
            item is not None
            for item in (
                primary or opportunity,
                portfolio_health,
                market_context,
                transaction_sizing,
            )
        )
        impact = min(5, available + (1 if available == 4 else 0))
        return self._factor(
            code="DATA_QUALITY",
            label="Jakość danych",
            impact=impact,
            max_impact=5,
            detail=f"Dostępne moduły danych: {available}/4.",
        )

    @staticmethod
    def _factor(
        *,
        code: str,
        label: str,
        impact: int,
        max_impact: int,
        detail: str,
    ) -> AdvisorConfidenceFactor:
        threshold = max(1, round(max_impact * 0.55))
        direction = "POSITIVE" if impact >= threshold else "NEGATIVE"
        return AdvisorConfidenceFactor(
            code=code,
            label=label,
            impact=impact,
            direction=direction,
            detail=detail,
        )

    @staticmethod
    def _level(score: int) -> str:
        if score >= 85:
            return "VERY_HIGH"
        if score >= 70:
            return "HIGH"
        if score >= 50:
            return "MEDIUM"
        if score >= 30:
            return "LOW"
        return "VERY_LOW"

    @staticmethod
    def _read(value: Any, name: str, default: Any = None) -> Any:
        if isinstance(value, dict):
            return value.get(name, default)
        if value is not None and hasattr(value, name):
            return getattr(value, name)
        return default

    @staticmethod
    def _int(value: Any) -> int:
        try:
            return int(round(float(value or 0)))
        except (TypeError, ValueError):
            return 0


advisor_confidence_engine = AdvisorConfidenceEngine()
