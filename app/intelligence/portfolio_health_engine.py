"""
Portfolio Health Engine
=======================

Pierwsza wersja silnika oceniającego kondycję całego portfela.

RC1.2.0b.8a.1:
- Overall Score,
- Cash Score,
- Concentration Score,
- Portfolio Value,
- alerty LOW_CASH, HIGH_CASH, CONCENTRATED_POSITION,
- rekomendacje wynikające z alertów.

Silnik nie zależy od GUI, bazy danych ani FastAPI.
Przyjmuje gotowe pozycje i wartość gotówki.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class PortfolioAlert:
    code: str
    severity: str
    title: str
    message: str
    ticker: str = ""
    value: float | None = None
    threshold: float | None = None


@dataclass(frozen=True, slots=True)
class PortfolioRecommendation:
    code: str
    priority: int
    title: str
    action: str
    reason: str
    ticker: str = ""


@dataclass(frozen=True, slots=True)
class PortfolioHealth:
    overall_score: int
    cash_score: int
    concentration_score: int

    portfolio_value: float
    positions_value: float
    cash: float
    cash_pct: float

    position_count: int
    largest_position_ticker: str
    largest_position_pct: float

    alerts: tuple[PortfolioAlert, ...] = field(default_factory=tuple)
    recommendations: tuple[PortfolioRecommendation, ...] = field(
        default_factory=tuple
    )


class PortfolioHealthEngine:
    """Oblicza podstawową ocenę kondycji całego portfela."""

    LOW_CASH_PCT = 5.0
    HIGH_CASH_PCT = 30.0
    TARGET_CASH_MIN_PCT = 10.0
    TARGET_CASH_MAX_PCT = 20.0

    CONCENTRATED_POSITION_PCT = 15.0
    VERY_CONCENTRATED_POSITION_PCT = 25.0

    def evaluate(
        self,
        *,
        positions: Iterable[Any] = (),
        cash: float = 0.0,
    ) -> PortfolioHealth:
        rows = [
            row
            for row in self._items(positions)
            if self._position_value(row) > 0.0
        ]

        positions_value = sum(
            self._position_value(row)
            for row in rows
        )
        safe_cash = max(0.0, self._number(cash))
        portfolio_value = positions_value + safe_cash

        cash_pct = (
            safe_cash / portfolio_value * 100.0
            if portfolio_value > 0.0
            else 0.0
        )

        weights = [
            (
                self._ticker(row),
                self._position_value(row) / portfolio_value * 100.0,
            )
            for row in rows
            if portfolio_value > 0.0
        ]
        weights.sort(key=lambda item: item[1], reverse=True)

        largest_ticker = weights[0][0] if weights else ""
        largest_pct = weights[0][1] if weights else 0.0

        cash_score = self._cash_score(
            cash_pct=cash_pct,
            portfolio_value=portfolio_value,
        )
        concentration_score = self._concentration_score(
            largest_position_pct=largest_pct,
            position_count=len(rows),
        )

        alerts = self._build_alerts(
            cash_pct=cash_pct,
            portfolio_value=portfolio_value,
            largest_ticker=largest_ticker,
            largest_pct=largest_pct,
        )
        recommendations = self._build_recommendations(alerts)

        overall_score = self._overall_score(
            cash_score=cash_score,
            concentration_score=concentration_score,
            portfolio_value=portfolio_value,
        )

        return PortfolioHealth(
            overall_score=overall_score,
            cash_score=cash_score,
            concentration_score=concentration_score,
            portfolio_value=round(portfolio_value, 2),
            positions_value=round(positions_value, 2),
            cash=round(safe_cash, 2),
            cash_pct=round(cash_pct, 2),
            position_count=len(rows),
            largest_position_ticker=largest_ticker,
            largest_position_pct=round(largest_pct, 2),
            alerts=alerts,
            recommendations=recommendations,
        )

    def _cash_score(
        self,
        *,
        cash_pct: float,
        portfolio_value: float,
    ) -> int:
        if portfolio_value <= 0.0:
            return 0

        if (
            self.TARGET_CASH_MIN_PCT
            <= cash_pct
            <= self.TARGET_CASH_MAX_PCT
        ):
            return 100

        if cash_pct < self.TARGET_CASH_MIN_PCT:
            ratio = cash_pct / self.TARGET_CASH_MIN_PCT
            return self._score(40 + ratio * 60)

        excess = cash_pct - self.TARGET_CASH_MAX_PCT
        range_to_max = 100.0 - self.TARGET_CASH_MAX_PCT
        return self._score(
            100.0 - excess / range_to_max * 80.0
        )

    def _concentration_score(
        self,
        *,
        largest_position_pct: float,
        position_count: int,
    ) -> int:
        if position_count <= 0:
            return 0

        if largest_position_pct <= 10.0:
            base = 100
        elif largest_position_pct <= self.CONCENTRATED_POSITION_PCT:
            base = 90
        elif largest_position_pct <= self.VERY_CONCENTRATED_POSITION_PCT:
            span = (
                self.VERY_CONCENTRATED_POSITION_PCT
                - self.CONCENTRATED_POSITION_PCT
            )
            penalty = (
                largest_position_pct
                - self.CONCENTRATED_POSITION_PCT
            ) / span * 40.0
            base = 90.0 - penalty
        else:
            penalty = min(
                45.0,
                (
                    largest_position_pct
                    - self.VERY_CONCENTRATED_POSITION_PCT
                ) * 1.8,
            )
            base = 50.0 - penalty

        if position_count == 1:
            base = min(base, 20)
        elif position_count == 2:
            base = min(base, 40)
        elif position_count < 5:
            base = min(base, 65)

        return self._score(base)

    def _overall_score(
        self,
        *,
        cash_score: int,
        concentration_score: int,
        portfolio_value: float,
    ) -> int:
        if portfolio_value <= 0.0:
            return 0

        return self._score(
            cash_score * 0.40
            + concentration_score * 0.60
        )

    def _build_alerts(
        self,
        *,
        cash_pct: float,
        portfolio_value: float,
        largest_ticker: str,
        largest_pct: float,
    ) -> tuple[PortfolioAlert, ...]:
        if portfolio_value <= 0.0:
            return ()

        alerts: list[PortfolioAlert] = []

        if cash_pct < self.LOW_CASH_PCT:
            alerts.append(
                PortfolioAlert(
                    code="LOW_CASH",
                    severity="HIGH",
                    title="Niski poziom gotówki",
                    message=(
                        "Wolna gotówka stanowi mniej niż "
                        f"{self.LOW_CASH_PCT:.0f}% portfela."
                    ),
                    value=round(cash_pct, 2),
                    threshold=self.LOW_CASH_PCT,
                )
            )
        elif cash_pct > self.HIGH_CASH_PCT:
            alerts.append(
                PortfolioAlert(
                    code="HIGH_CASH",
                    severity="MEDIUM",
                    title="Wysoki poziom gotówki",
                    message=(
                        "Gotówka stanowi więcej niż "
                        f"{self.HIGH_CASH_PCT:.0f}% portfela."
                    ),
                    value=round(cash_pct, 2),
                    threshold=self.HIGH_CASH_PCT,
                )
            )

        if largest_pct > self.CONCENTRATED_POSITION_PCT:
            severity = (
                "HIGH"
                if largest_pct
                > self.VERY_CONCENTRATED_POSITION_PCT
                else "MEDIUM"
            )
            alerts.append(
                PortfolioAlert(
                    code="CONCENTRATED_POSITION",
                    severity=severity,
                    title="Skoncentrowana pozycja",
                    message=(
                        f"{largest_ticker} stanowi "
                        f"{largest_pct:.1f}% wartości portfela."
                    ),
                    ticker=largest_ticker,
                    value=round(largest_pct, 2),
                    threshold=self.CONCENTRATED_POSITION_PCT,
                )
            )

        return tuple(alerts)

    def _build_recommendations(
        self,
        alerts: Iterable[PortfolioAlert],
    ) -> tuple[PortfolioRecommendation, ...]:
        recommendations: list[PortfolioRecommendation] = []

        for alert in alerts:
            if alert.code == "LOW_CASH":
                recommendations.append(
                    PortfolioRecommendation(
                        code="BUILD_CASH_BUFFER",
                        priority=90,
                        title="Odbuduj bufor gotówkowy",
                        action=(
                            "Ogranicz nowe zakupy do czasu zwiększenia "
                            "wolnej gotówki."
                        ),
                        reason=alert.message,
                    )
                )
            elif alert.code == "HIGH_CASH":
                recommendations.append(
                    PortfolioRecommendation(
                        code="DEPLOY_EXCESS_CASH",
                        priority=60,
                        title="Zaplanuj wykorzystanie gotówki",
                        action=(
                            "Przeznacz nadwyżkę na najlepsze okazje "
                            "zgodne z planem zakupów."
                        ),
                        reason=alert.message,
                    )
                )
            elif alert.code == "CONCENTRATED_POSITION":
                recommendations.append(
                    PortfolioRecommendation(
                        code="REDUCE_CONCENTRATION",
                        priority=(
                            95
                            if alert.severity == "HIGH"
                            else 75
                        ),
                        title="Zmniejsz koncentrację pozycji",
                        action=(
                            "Nie zwiększaj pozycji i rozważ częściową "
                            "redukcję lub rozwodnienie jej udziału."
                        ),
                        reason=alert.message,
                        ticker=alert.ticker,
                    )
                )

        recommendations.sort(
            key=lambda item: (
                -item.priority,
                item.code,
                item.ticker,
            )
        )
        return tuple(recommendations)

    @staticmethod
    def _items(value: Iterable[Any] | None) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, tuple):
            return list(value)
        if isinstance(value, (str, bytes, dict)):
            return []
        try:
            return list(value)
        except TypeError:
            return []

    @classmethod
    def _position_value(cls, row: Any) -> float:
        return max(
            0.0,
            cls._number(
                cls._read(
                    row,
                    "value_pln",
                    "market_value",
                    "value",
                    default=0.0,
                )
            ),
        )

    @classmethod
    def _ticker(cls, row: Any) -> str:
        return str(
            cls._read(row, "ticker", default="")
            or ""
        ).strip().upper()

    @staticmethod
    def _read(
        value: Any,
        *names: str,
        default: Any = None,
    ) -> Any:
        for name in names:
            if isinstance(value, dict) and name in value:
                return value[name]
            if value is not None and hasattr(value, name):
                return getattr(value, name)
        return default

    @staticmethod
    def _number(value: Any) -> float:
        try:
            return float(value or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _score(value: float) -> int:
        return max(0, min(100, int(round(value))))


portfolio_health_engine = PortfolioHealthEngine()
