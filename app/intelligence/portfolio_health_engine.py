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
    diversification_score: int
    sector_score: int
    market_score: int
    currency_score: int

    risk_score: int
    risk_level: str
    position_risk_score: int
    sector_risk_score: int
    market_risk_score: int
    currency_risk_score: int
    cash_risk_score: int

    portfolio_value: float
    positions_value: float
    cash: float
    cash_pct: float

    position_count: int
    sector_count: int
    market_count: int
    currency_count: int
    sector_data_coverage_pct: float

    largest_position_ticker: str
    largest_position_pct: float
    largest_sector: str
    largest_sector_pct: float
    largest_market: str
    largest_market_pct: float
    largest_currency: str
    largest_currency_pct: float

    alerts: tuple[PortfolioAlert, ...] = field(default_factory=tuple)
    recommendations: tuple[PortfolioRecommendation, ...] = field(
        default_factory=tuple
    )


class PortfolioHealthEngine:
    """Oblicza podstawową ocenę kondycji całego portfela."""

    MISSING_GROUP_LABELS = {
        "",
        "NIEZNANY",
        "NIEZNANA",
        "NIEPRZYPISANY",
        "NIEPRZYPISANA",
        "UNKNOWN",
        "UNASSIGNED",
        "N/A",
        "NA",
        "ND",
        "BRAK",
    }

    LOW_CASH_PCT = 5.0
    HIGH_CASH_PCT = 30.0
    TARGET_CASH_MIN_PCT = 10.0
    TARGET_CASH_MAX_PCT = 20.0

    CONCENTRATED_POSITION_PCT = 15.0
    VERY_CONCENTRATED_POSITION_PCT = 25.0

    CONCENTRATED_SECTOR_PCT = 35.0
    VERY_CONCENTRATED_SECTOR_PCT = 50.0

    CONCENTRATED_MARKET_PCT = 80.0
    CONCENTRATED_CURRENCY_PCT = 80.0

    MEDIUM_RISK_SCORE = 35
    HIGH_RISK_SCORE = 65

    MIN_SECTOR_DATA_COVERAGE_PCT = 70.0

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

        sector_data_coverage_pct = self._data_coverage_pct(
            rows,
            key="sector",
            portfolio_value=portfolio_value,
        )
        sector_data_complete = (
            sector_data_coverage_pct
            >= self.MIN_SECTOR_DATA_COVERAGE_PCT
        )

        sector_exposure = self._group_exposure(
            rows,
            key="sector",
            portfolio_value=portfolio_value,
            fallback="NIEZNANY",
        )
        market_exposure = self._group_exposure(
            rows,
            key="market",
            portfolio_value=portfolio_value,
            fallback="NIEZNANY",
        )
        currency_exposure = self._group_exposure(
            rows,
            key="currency",
            portfolio_value=portfolio_value,
            fallback="NIEZNANA",
        )

        largest_sector, largest_sector_pct = self._largest_group(
            sector_exposure
        )
        largest_market, largest_market_pct = self._largest_group(
            market_exposure
        )
        largest_currency, largest_currency_pct = self._largest_group(
            currency_exposure
        )

        cash_score = self._cash_score(
            cash_pct=cash_pct,
            portfolio_value=portfolio_value,
        )
        concentration_score = self._concentration_score(
            largest_position_pct=largest_pct,
            position_count=len(rows),
        )
        if portfolio_value <= 0.0:
            sector_score = 0
        elif sector_data_complete:
            sector_score = self._group_score(
                largest_pct=largest_sector_pct,
                group_count=len(sector_exposure),
                preferred_min_groups=4,
                concentration_limit=self.CONCENTRATED_SECTOR_PCT,
            )
        else:
            sector_score = 50
        market_score = self._group_score(
            largest_pct=largest_market_pct,
            group_count=len(market_exposure),
            preferred_min_groups=2,
            concentration_limit=self.CONCENTRATED_MARKET_PCT,
        )
        currency_score = self._group_score(
            largest_pct=largest_currency_pct,
            group_count=len(currency_exposure),
            preferred_min_groups=2,
            concentration_limit=self.CONCENTRATED_CURRENCY_PCT,
        )
        diversification_score = self._score(
            sector_score * 0.50
            + market_score * 0.25
            + currency_score * 0.25
        )

        position_risk_score = self._position_risk_score(
            largest_position_pct=largest_pct,
            position_count=len(rows),
        )
        sector_risk_score = (
            self._group_risk_score(
                largest_pct=largest_sector_pct,
                concentration_limit=self.CONCENTRATED_SECTOR_PCT,
            )
            if sector_data_complete
            else 0
        )
        market_risk_score = self._group_risk_score(
            largest_pct=largest_market_pct,
            concentration_limit=self.CONCENTRATED_MARKET_PCT,
        )
        currency_risk_score = self._group_risk_score(
            largest_pct=largest_currency_pct,
            concentration_limit=self.CONCENTRATED_CURRENCY_PCT,
        )
        cash_risk_score = self._cash_risk_score(
            cash_pct=cash_pct,
            portfolio_value=portfolio_value,
        )
        risk_score = self._score(
            position_risk_score * 0.35
            + sector_risk_score * 0.25
            + market_risk_score * 0.15
            + currency_risk_score * 0.15
            + cash_risk_score * 0.10
        )
        risk_level = self._risk_level(risk_score)

        alerts = self._build_alerts(
            cash_pct=cash_pct,
            portfolio_value=portfolio_value,
            largest_ticker=largest_ticker,
            largest_pct=largest_pct,
            largest_sector=largest_sector,
            largest_sector_pct=largest_sector_pct,
            largest_market=largest_market,
            largest_market_pct=largest_market_pct,
            largest_currency=largest_currency,
            largest_currency_pct=largest_currency_pct,
            risk_score=risk_score,
            sector_data_coverage_pct=sector_data_coverage_pct,
            sector_data_complete=sector_data_complete,
        )
        recommendations = self._build_recommendations(alerts)

        overall_score = self._overall_score(
            cash_score=cash_score,
            concentration_score=concentration_score,
            diversification_score=diversification_score,
            portfolio_value=portfolio_value,
        )

        return PortfolioHealth(
            overall_score=overall_score,
            cash_score=cash_score,
            concentration_score=concentration_score,
            diversification_score=diversification_score,
            sector_score=sector_score,
            market_score=market_score,
            currency_score=currency_score,
            risk_score=risk_score,
            risk_level=risk_level,
            position_risk_score=position_risk_score,
            sector_risk_score=sector_risk_score,
            market_risk_score=market_risk_score,
            currency_risk_score=currency_risk_score,
            cash_risk_score=cash_risk_score,
            portfolio_value=round(portfolio_value, 2),
            positions_value=round(positions_value, 2),
            cash=round(safe_cash, 2),
            cash_pct=round(cash_pct, 2),
            position_count=len(rows),
            sector_count=len(sector_exposure),
            market_count=len(market_exposure),
            currency_count=len(currency_exposure),
            sector_data_coverage_pct=round(
                sector_data_coverage_pct,
                2,
            ),
            largest_position_ticker=largest_ticker,
            largest_position_pct=round(largest_pct, 2),
            largest_sector=largest_sector,
            largest_sector_pct=round(largest_sector_pct, 2),
            largest_market=largest_market,
            largest_market_pct=round(largest_market_pct, 2),
            largest_currency=largest_currency,
            largest_currency_pct=round(largest_currency_pct, 2),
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
        diversification_score: int,
        portfolio_value: float,
    ) -> int:
        if portfolio_value <= 0.0:
            return 0

        return self._score(
            cash_score * 0.30
            + concentration_score * 0.35
            + diversification_score * 0.35
        )

    def _position_risk_score(
        self,
        *,
        largest_position_pct: float,
        position_count: int,
    ) -> int:
        if position_count <= 0:
            return 0

        if largest_position_pct <= 10.0:
            base = 5.0
        elif largest_position_pct <= self.CONCENTRATED_POSITION_PCT:
            base = 15.0
        elif largest_position_pct <= self.VERY_CONCENTRATED_POSITION_PCT:
            base = 15.0 + (
                largest_position_pct
                - self.CONCENTRATED_POSITION_PCT
            ) * 3.5
        else:
            base = 50.0 + (
                largest_position_pct
                - self.VERY_CONCENTRATED_POSITION_PCT
            ) * 1.8

        if position_count == 1:
            base = max(base, 90.0)
        elif position_count == 2:
            base = max(base, 75.0)
        elif position_count < 5:
            base = max(base, 55.0)

        return self._score(base)

    def _group_risk_score(
        self,
        *,
        largest_pct: float,
        concentration_limit: float,
    ) -> int:
        if largest_pct <= 0.0:
            return 0

        if largest_pct <= concentration_limit:
            return self._score(
                largest_pct / concentration_limit * 30.0
            )

        excess = largest_pct - concentration_limit
        range_to_max = max(
            1.0,
            100.0 - concentration_limit,
        )
        return self._score(
            30.0 + excess / range_to_max * 70.0
        )

    def _cash_risk_score(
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
            return 0

        if cash_pct < self.TARGET_CASH_MIN_PCT:
            deficit = self.TARGET_CASH_MIN_PCT - cash_pct
            return self._score(
                deficit / self.TARGET_CASH_MIN_PCT * 100.0
            )

        excess = cash_pct - self.TARGET_CASH_MAX_PCT
        return self._score(
            excess
            / (
                100.0
                - self.TARGET_CASH_MAX_PCT
            )
            * 100.0
        )

    def _risk_level(self, risk_score: int) -> str:
        if risk_score >= self.HIGH_RISK_SCORE:
            return "HIGH"
        if risk_score >= self.MEDIUM_RISK_SCORE:
            return "MEDIUM"
        return "LOW"

    def _group_score(
        self,
        *,
        largest_pct: float,
        group_count: int,
        preferred_min_groups: int,
        concentration_limit: float,
    ) -> int:
        if group_count <= 0:
            return 0

        count_score = min(
            100.0,
            group_count / preferred_min_groups * 100.0,
        )

        if largest_pct <= concentration_limit:
            concentration_component = 100.0
        else:
            excess = largest_pct - concentration_limit
            concentration_component = max(
                0.0,
                100.0 - excess * 2.0,
            )

        return self._score(
            count_score * 0.45
            + concentration_component * 0.55
        )

    def _group_exposure(
        self,
        rows: Iterable[Any],
        *,
        key: str,
        portfolio_value: float,
        fallback: str,
    ) -> dict[str, float]:
        totals: dict[str, float] = {}

        for row in rows:
            label = str(
                self._read(row, key, default="")
                or fallback
            ).strip().upper() or fallback
            totals[label] = (
                totals.get(label, 0.0)
                + self._position_value(row)
            )

        if portfolio_value <= 0.0:
            return {}

        return {
            label: value / portfolio_value * 100.0
            for label, value in totals.items()
        }

    def _data_coverage_pct(
        self,
        rows: Iterable[Any],
        *,
        key: str,
        portfolio_value: float,
    ) -> float:
        if portfolio_value <= 0.0:
            return 0.0

        covered_value = sum(
            self._position_value(row)
            for row in rows
            if not self._is_missing_group_label(
                self._read(row, key, default="")
            )
        )

        return min(
            100.0,
            covered_value / portfolio_value * 100.0,
        )

    @classmethod
    def _is_missing_group_label(
        cls,
        value: Any,
    ) -> bool:
        label = str(value or "").strip().upper()
        return label in cls.MISSING_GROUP_LABELS

    @staticmethod
    def _largest_group(
        exposure: dict[str, float],
    ) -> tuple[str, float]:
        if not exposure:
            return "", 0.0

        return max(
            exposure.items(),
            key=lambda item: item[1],
        )

    def _build_alerts(
        self,
        *,
        cash_pct: float,
        portfolio_value: float,
        largest_ticker: str,
        largest_pct: float,
        largest_sector: str,
        largest_sector_pct: float,
        largest_market: str,
        largest_market_pct: float,
        largest_currency: str,
        largest_currency_pct: float,
        risk_score: int,
        sector_data_coverage_pct: float,
        sector_data_complete: bool,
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

        if (
            sector_data_complete
            and largest_sector_pct > self.CONCENTRATED_SECTOR_PCT
        ):
            alerts.append(
                PortfolioAlert(
                    code="SECTOR_CONCENTRATION",
                    severity=(
                        "HIGH"
                        if largest_sector_pct
                        > self.VERY_CONCENTRATED_SECTOR_PCT
                        else "MEDIUM"
                    ),
                    title="Koncentracja sektorowa",
                    message=(
                        f"Sektor {largest_sector} stanowi "
                        f"{largest_sector_pct:.1f}% wartości portfela."
                    ),
                    value=round(largest_sector_pct, 2),
                    threshold=self.CONCENTRATED_SECTOR_PCT,
                )
            )

        if not sector_data_complete:
            alerts.append(
                PortfolioAlert(
                    code="SECTOR_DATA_MISSING",
                    severity="MEDIUM",
                    title="Niepełne dane sektorowe",
                    message=(
                        "Dane sektorowe obejmują tylko "
                        f"{sector_data_coverage_pct:.1f}% "
                        "wartości portfela."
                    ),
                    value=round(
                        sector_data_coverage_pct,
                        2,
                    ),
                    threshold=self.MIN_SECTOR_DATA_COVERAGE_PCT,
                )
            )

        if largest_market_pct > self.CONCENTRATED_MARKET_PCT:
            alerts.append(
                PortfolioAlert(
                    code="MARKET_CONCENTRATION",
                    severity="MEDIUM",
                    title="Koncentracja rynkowa",
                    message=(
                        f"Rynek {largest_market} stanowi "
                        f"{largest_market_pct:.1f}% wartości portfela."
                    ),
                    value=round(largest_market_pct, 2),
                    threshold=self.CONCENTRATED_MARKET_PCT,
                )
            )

        if largest_currency_pct > self.CONCENTRATED_CURRENCY_PCT:
            alerts.append(
                PortfolioAlert(
                    code="CURRENCY_CONCENTRATION",
                    severity="MEDIUM",
                    title="Koncentracja walutowa",
                    message=(
                        f"Waluta {largest_currency} stanowi "
                        f"{largest_currency_pct:.1f}% wartości portfela."
                    ),
                    value=round(largest_currency_pct, 2),
                    threshold=self.CONCENTRATED_CURRENCY_PCT,
                )
            )

        total_risk = risk_score

        if total_risk >= self.HIGH_RISK_SCORE:
            alerts.append(
                PortfolioAlert(
                    code="HIGH_PORTFOLIO_RISK",
                    severity="HIGH",
                    title="Wysokie ryzyko portfela",
                    message=(
                        "Łączne ryzyko portfela przekracza "
                        "bezpieczny poziom."
                    ),
                    value=float(total_risk),
                    threshold=float(self.HIGH_RISK_SCORE),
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
            elif alert.code == "SECTOR_CONCENTRATION":
                recommendations.append(
                    PortfolioRecommendation(
                        code="DIVERSIFY_SECTORS",
                        priority=80,
                        title="Zwiększ dywersyfikację sektorową",
                        action=(
                            "Nowe zakupy kieruj do sektorów o małym "
                            "udziale zamiast zwiększać dominujący sektor."
                        ),
                        reason=alert.message,
                    )
                )
            elif alert.code == "SECTOR_DATA_MISSING":
                recommendations.append(
                    PortfolioRecommendation(
                        code="COMPLETE_SECTOR_DATA",
                        priority=70,
                        title="Uzupełnij dane sektorowe",
                        action=(
                            "Uzupełnij sektory pozycji przed oceną "
                            "dywersyfikacji sektorowej."
                        ),
                        reason=alert.message,
                    )
                )
            elif alert.code == "MARKET_CONCENTRATION":
                recommendations.append(
                    PortfolioRecommendation(
                        code="DIVERSIFY_MARKETS",
                        priority=65,
                        title="Zwiększ dywersyfikację rynkową",
                        action=(
                            "Rozważ budowę ekspozycji na dodatkowy rynek."
                        ),
                        reason=alert.message,
                    )
                )
            elif alert.code == "CURRENCY_CONCENTRATION":
                recommendations.append(
                    PortfolioRecommendation(
                        code="DIVERSIFY_CURRENCIES",
                        priority=55,
                        title="Zwiększ dywersyfikację walutową",
                        action=(
                            "Rozważ część nowych inwestycji w innej walucie."
                        ),
                        reason=alert.message,
                    )
                )

            elif alert.code == "HIGH_PORTFOLIO_RISK":
                recommendations.append(
                    PortfolioRecommendation(
                        code="REDUCE_PORTFOLIO_RISK",
                        priority=100,
                        title="Zmniejsz łączne ryzyko portfela",
                        action=(
                            "Wstrzymaj zwiększanie największych "
                            "ekspozycji i zaplanuj redukcję ryzyka."
                        ),
                        reason=alert.message,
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
