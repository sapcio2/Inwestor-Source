"""
Portfolio Intelligence
======================

Analiza pojedynczych pozycji portfela Inwestora 4.0.

Etap 1:
- jednolita struktura wyniku,
- prosta ocena punktowa 0-100,
- rekomendacja oparta na regułach.
"""

from dataclasses import dataclass, field

from app.core.instrument_identity import instrument_key
from app.core.services.portfolio_service import PortfolioPosition
from app.core.services.portfolio_thresholds import (
    PortfolioThresholds,
)
from app.core.services.scanner_service import (
    ScannerSnapshot,
    scanner_service,
)


@dataclass(slots=True)
class PortfolioInsight:
    """Wynik analizy pojedynczej spółki."""

    ticker: str
    score: int
    trend: str
    risk: str
    buy_strength: int
    sell_strength: int
    confidence: int
    recommendation: str

    technical_score: int | None = None
    scan_signal: str = ""
    rsi: float | None = None
    scan_time: str = ""

    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class PortfolioRanking:
    """Podsumowanie analizy całego portfela."""

    insights: list[PortfolioInsight]
    best_stock: PortfolioInsight | None
    best_buy: PortfolioInsight | None
    highest_risk: PortfolioInsight | None
    weakest_stock: PortfolioInsight | None
    portfolio_score: int
    priority: str


class PortfolioIntelligence:
    """Buduje podstawową ocenę pojedynczej pozycji portfela."""



    def rank_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> PortfolioRanking:
        """
        Analizuje pozycje i buduje podsumowanie całego portfela.

        Wyniki techniczne są automatycznie pobierane przez
        ScannerService. Parametr trends pozostaje dostępny dla
        zgodności ze starszym kodem i może nadpisać trend skanera.
        """

        insights = self.analyze_portfolio(
            positions,
            trends=trends,
            upcoming_events=upcoming_events,
        )

        return self.build_ranking(insights)

    def build_ranking(
        self,
        insights: list[PortfolioInsight],
    ) -> PortfolioRanking:
        """
        Wybiera najważniejsze pozycje z gotowych analiz.
        """

        if not insights:
            return PortfolioRanking(
                insights=[],
                best_stock=None,
                best_buy=None,
                highest_risk=None,
                weakest_stock=None,
                portfolio_score=0,
                priority="Brak pozycji do analizy.",
            )

        ordered = sorted(
            insights,
            key=lambda insight: insight.score,
            reverse=True,
        )

        best_stock = ordered[0]

        best_buy = max(
            ordered,
            key=lambda insight: (
                insight.buy_strength,
                insight.score,
                insight.confidence,
            ),
        )

        risk_priority = {
            "LOW": 1,
            "MEDIUM": 2,
            "HIGH": 3,
        }

        highest_risk = max(
            ordered,
            key=lambda insight: (
                risk_priority.get(insight.risk, 0),
                insight.sell_strength,
                -insight.score,
            ),
        )

        weakest_stock = min(
            ordered,
            key=lambda insight: (
                insight.score,
                -insight.sell_strength,
            ),
        )

        portfolio_score = round(
            sum(insight.score for insight in ordered)
            / len(ordered)
        )

        priority = self._build_portfolio_priority(
            best_buy=best_buy,
            highest_risk=highest_risk,
            weakest_stock=weakest_stock,
        )

        return PortfolioRanking(
            insights=ordered,
            best_stock=best_stock,
            best_buy=best_buy,
            highest_risk=highest_risk,
            weakest_stock=weakest_stock,
            portfolio_score=portfolio_score,
            priority=priority,
        )

    @staticmethod
    def _build_portfolio_priority(
        *,
        best_buy: PortfolioInsight,
        highest_risk: PortfolioInsight,
        weakest_stock: PortfolioInsight,
    ) -> str:
        """Buduje jedno główne zalecenie dla całego portfela."""

        if highest_risk.risk == "HIGH":
            return (
                f"Najpierw ogranicz ryzyko pozycji "
                f"{highest_risk.ticker}."
            )

        if weakest_stock.score < PortfolioThresholds.WEAK_POSITION_SCORE:
            return (
                f"Przeanalizuj możliwość redukcji pozycji "
                f"{weakest_stock.ticker}."
            )

        if best_buy.buy_strength >= PortfolioThresholds.STRONG_BUY_STRENGTH:
            return (
                f"Najlepszym kandydatem do obserwacji pod zakup "
                f"jest {best_buy.ticker}."
            )

        return (
            "Nie ma obecnie silnego sygnału działania. "
            "Obserwuj portfel i zachowaj dyscyplinę."
        )

    def analyze_position(
        self,
        position: PortfolioPosition,
        *,
        scan: ScannerSnapshot | None = None,
        trend: str | None = None,
        has_upcoming_event: bool = False,
    ) -> PortfolioInsight:
        """
        Analizuje rzeczywistą pozycję pobraną z PortfolioService.

        Jeżeli jest dostępny wynik skanera, analiza wykorzystuje:
        - trend techniczny,
        - technical_score,
        - sygnał skanera,
        - RSI,
        - czas wykonania skanu.
        """

        effective_trend = trend

        if effective_trend is None:
            effective_trend = (
                scan.normalized_trend
                if scan is not None
                else "NEUTRAL"
            )

        return self.analyze(
            ticker=position.ticker,
            position_weight=position.position_weight,
            profit_loss_pct=position.profit_loss_pct,
            trend=effective_trend,
            has_upcoming_event=has_upcoming_event,
            technical_score=(
                scan.technical_score
                if scan is not None
                else None
            ),
            scan_signal=(
                scan.scan_signal
                if scan is not None
                else ""
            ),
            rsi=(
                scan.rsi
                if scan is not None
                else None
            ),
            scan_time=(
                scan.scan_time
                if scan is not None
                else ""
            ),
        )

    def analyze_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> list[PortfolioInsight]:
        """
        Analizuje wszystkie pozycje i zwraca ranking według oceny.

        ScannerService pobiera wyniki dla wszystkich tickerów
        jednym zapytaniem do bazy danych.
        """

        trends = {
            str(key).strip().upper(): str(trend).strip().upper()
            for key, trend in (trends or {}).items()
        }

        upcoming_events = {
            str(key).strip().upper()
            for key in (upcoming_events or set())
        }

        scans = scanner_service.get_scans_by_identity(
            (
                position.market,
                position.ticker,
            )
            for position in positions
        )

        insights: list[PortfolioInsight] = []

        for position in positions:
            ticker = position.ticker.strip().upper()
            identity = instrument_key(
                ticker,
                position.market,
            )
            scan = scans.get(identity)

            trend_override = trends.get(
                identity,
                trends.get(ticker),
            )

            insights.append(
                self.analyze_position(
                    position,
                    scan=scan,
                    trend=trend_override,
                    has_upcoming_event=(
                        identity in upcoming_events
                        or ticker in upcoming_events
                    ),
                )
            )

        return sorted(
            insights,
            key=lambda insight: insight.score,
            reverse=True,
        )

    def analyze(
        self,
        ticker: str,
        *,
        position_weight: float = 0.0,
        profit_loss_pct: float = 0.0,
        trend: str = "NEUTRAL",
        has_upcoming_event: bool = False,
        technical_score: int | None = None,
        scan_signal: str = "",
        rsi: float | None = None,
        scan_time: str = "",
    ) -> PortfolioInsight:
        """
        Analizuje pojedynczą spółkę.

        Parametry:
        - ticker: symbol spółki,
        - position_weight: udział pozycji w portfelu w procentach,
        - profit_loss_pct: bieżący wynik pozycji w procentach,
        - trend: UP, DOWN albo NEUTRAL,
        - has_upcoming_event: raport lub inne ważne wydarzenie,
        - technical_score: ocena techniczna skanera 0-100,
        - scan_signal: tekstowy sygnał skanera,
        - rsi: bieżąca wartość RSI,
        - scan_time: czas ostatniego skanu.
        """

        normalized_ticker = ticker.strip().upper()
        normalized_trend = trend.strip().upper()

        score = 50
        reasons: list[str] = []
        warnings: list[str] = []

        score += self._score_trend(
            trend=normalized_trend,
            reasons=reasons,
            warnings=warnings,
        )

        score += self._score_technical(
            technical_score=technical_score,
            scan_signal=scan_signal,
            rsi=rsi,
            reasons=reasons,
            warnings=warnings,
        )

        score += self._score_position_weight(
            position_weight=position_weight,
            reasons=reasons,
            warnings=warnings,
        )

        score += self._score_profit_loss(
            profit_loss_pct=profit_loss_pct,
            reasons=reasons,
            warnings=warnings,
        )

        if has_upcoming_event:
            score -= 8
            warnings.append(
                "Wkrótce ważne wydarzenie lub raport spółki."
            )

        score = max(0, min(score, 100))

        risk = self._build_risk(
            position_weight=position_weight,
            has_upcoming_event=has_upcoming_event,
        )

        buy_strength = self._build_buy_strength(
            score=score,
            risk=risk,
        )

        sell_strength = self._build_sell_strength(
            score=score,
            risk=risk,
        )

        confidence = self._build_confidence(
            trend=normalized_trend,
            has_upcoming_event=has_upcoming_event,
        )

        recommendation = self._build_recommendation(
            score=score,
            risk=risk,
        )

        return PortfolioInsight(
            ticker=normalized_ticker,
            score=score,
            trend=normalized_trend,
            risk=risk,
            buy_strength=buy_strength,
            sell_strength=sell_strength,
            confidence=confidence,
            recommendation=recommendation,
            technical_score=technical_score,
            scan_signal=scan_signal.strip(),
            rsi=rsi,
            scan_time=scan_time,
            reasons=reasons,
            warnings=warnings,
        )


    @staticmethod
    def _score_technical(
        technical_score: int | None,
        scan_signal: str,
        rsi: float | None,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        """
        Zamienia ocenę skanera 0-100 na korektę wyniku -20 do +20.

        Neutralnym punktem jest 50. Dzięki temu wynik skanera
        wzmacnia ocenę pozycji, ale nie zastępuje kontroli ryzyka,
        udziału pozycji i bieżącego wyniku inwestycji.
        """

        if technical_score is None:
            warnings.append(
                "Brak aktualnego wyniku skanera technicznego."
            )
            return 0

        normalized_score = max(
            0,
            min(int(technical_score), 100),
        )

        adjustment = round(
            (normalized_score - 50) * 0.4
        )
        adjustment = max(-20, min(adjustment, 20))

        signal = scan_signal.strip()

        if normalized_score >= 75:
            reasons.append(
                f"Silna ocena techniczna: "
                f"{normalized_score}/100."
            )
        elif normalized_score >= 55:
            reasons.append(
                f"Dodatnia ocena techniczna: "
                f"{normalized_score}/100."
            )
        elif normalized_score < 40:
            warnings.append(
                f"Słaba ocena techniczna: "
                f"{normalized_score}/100."
            )
        else:
            reasons.append(
                f"Neutralna ocena techniczna: "
                f"{normalized_score}/100."
            )

        if signal:
            reasons.append(
                f"Sygnał skanera: {signal}."
            )

        if rsi is not None:
            if rsi >= 75:
                warnings.append(
                    f"RSI {rsi:.1f} wskazuje możliwe wykupienie."
                )
                adjustment -= 3
            elif rsi <= 25:
                warnings.append(
                    f"RSI {rsi:.1f} wskazuje silne wyprzedanie."
                )
            else:
                reasons.append(
                    f"RSI znajduje się na poziomie {rsi:.1f}."
                )

        return max(-20, min(adjustment, 20))

    @staticmethod
    def _score_trend(
        trend: str,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        if trend == "UP":
            reasons.append("Trend pozycji jest wzrostowy.")
            return 15

        if trend == "DOWN":
            warnings.append("Trend pozycji jest spadkowy.")
            return -15

        reasons.append("Trend pozycji jest neutralny.")
        return 0

    @staticmethod
    def _score_position_weight(
        position_weight: float,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        if position_weight >= PortfolioThresholds.HIGH_RISK_WEIGHT:
            warnings.append(
                "Pozycja ma bardzo duży udział w portfelu."
            )
            return -20

        if position_weight >= 12:
            warnings.append(
                "Pozycja ma podwyższony udział w portfelu."
            )
            return -10

        if position_weight > 0:
            reasons.append(
                "Udział pozycji w portfelu jest kontrolowany."
            )
            return 5

        return 0

    @staticmethod
    def _score_profit_loss(
        profit_loss_pct: float,
        reasons: list[str],
        warnings: list[str],
    ) -> int:
        if profit_loss_pct >= 15:
            reasons.append("Pozycja wypracowała wysoki zysk.")
            return 8

        if profit_loss_pct >= 3:
            reasons.append("Pozycja znajduje się na zysku.")
            return 4

        if profit_loss_pct <= -15:
            warnings.append("Pozycja generuje wysoką stratę.")
            return -12

        if profit_loss_pct <= -5:
            warnings.append("Pozycja znajduje się na stracie.")
            return -6

        return 0

    @staticmethod
    def _build_risk(
        position_weight: float,
        has_upcoming_event: bool,
    ) -> str:
        if position_weight >= PortfolioThresholds.HIGH_RISK_WEIGHT:
            return "HIGH"

        if position_weight >= PortfolioThresholds.MEDIUM_RISK_WEIGHT or has_upcoming_event:
            return "MEDIUM"

        return "LOW"

    @staticmethod
    def _build_buy_strength(score: int, risk: str) -> int:
        penalty = {
            "LOW": 0,
            "MEDIUM": PortfolioThresholds.MEDIUM_RISK_ADJUSTMENT,
            "HIGH": PortfolioThresholds.HIGH_RISK_ADJUSTMENT,
        }.get(risk, 0)

        return max(0, min(score - penalty, 100))

    @staticmethod
    def _build_sell_strength(score: int, risk: str) -> int:
        risk_bonus = {
            "LOW": 0,
            "MEDIUM": PortfolioThresholds.MEDIUM_RISK_ADJUSTMENT,
            "HIGH": PortfolioThresholds.HIGH_RISK_ADJUSTMENT,
        }.get(risk, 0)

        return max(0, min(100 - score + risk_bonus, 100))

    @staticmethod
    def _build_confidence(
        trend: str,
        has_upcoming_event: bool,
    ) -> int:
        confidence = 70

        if trend in {"UP", "DOWN"}:
            confidence += 10

        if has_upcoming_event:
            confidence -= 15

        return max(0, min(confidence, 100))

    @staticmethod
    def _build_recommendation(score: int, risk: str) -> str:
        if risk == "HIGH":
            return "NIE ZWIĘKSZAJ"

        if score >= PortfolioThresholds.BUY_RECOMMENDATION_SCORE:
            return "DOKUP PRZY KOREKCIE"

        if score >= PortfolioThresholds.WATCH_RECOMMENDATION_SCORE:
            return "OBSERWUJ"

        if score >= PortfolioThresholds.HOLD_RECOMMENDATION_SCORE:
            return "WSTRZYMAJ SIĘ"

        return "ROZWAŻ REDUKCJĘ"


portfolio_intelligence = PortfolioIntelligence()
