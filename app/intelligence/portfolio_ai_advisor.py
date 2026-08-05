"""
Portfolio AI Advisor
====================

Silnik priorytetyzujący działania dla całego portfela.

RC1.3.0e.1:
- wybór najważniejszej decyzji,
- wybór najlepszej okazji,
- wskazanie największego ryzyka,
- blokowanie zakupów przy krytycznie niskiej gotówce,
- wykorzystanie Portfolio Health, DecisionItem i Action Plan,
- deterministyczne, testowalne rekomendacje,
- brak zależności od GUI, FastAPI i bazy danych.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Iterable

from app.intelligence.advisor_narrative import (
    build_advisor_narrative,
)
from app.intelligence.transaction_sizing_engine import (
    TransactionSizing,
    TransactionSizingEngine,
)
from app.intelligence.advisor_action_plan_engine import (
    AdvisorActionPlan,
    AdvisorActionPlanEngine,
)
from app.intelligence.advisor_confidence_engine import (
    AdvisorConfidence,
    AdvisorConfidenceEngine,
)
from app.intelligence.advisor_explainability_engine import (
    AdvisorExplainability,
    AdvisorExplainabilityEngine,
)


@dataclass(frozen=True, slots=True)
class AdvisorRecommendation:
    priority: int
    category: str
    title: str
    summary: str
    reason: str
    action: str
    expected_impact: int
    affected_ticker: str = ""
    confidence: int = 0
    blocking_issue: str = ""
    source_code: str = ""


@dataclass(frozen=True, slots=True)
class PortfolioAdvisorReport:
    headline: str
    summary: str
    primary: AdvisorRecommendation | None
    opportunity: AdvisorRecommendation | None
    risk: AdvisorRecommendation | None
    recommendations: tuple[AdvisorRecommendation, ...] = field(
        default_factory=tuple
    )
    transaction_sizing: TransactionSizing | None = None
    action_plan_steps: AdvisorActionPlan | None = None
    advisor_confidence: AdvisorConfidence | None = None
    advisor_explainability: AdvisorExplainability | None = None


class PortfolioAIAdvisor:
    """Buduje priorytety działań z istniejących danych analitycznych."""

    def __init__(
        self,
        *,
        transaction_sizing_engine: TransactionSizingEngine | None = None,
        action_plan_engine: AdvisorActionPlanEngine | None = None,
        confidence_engine: AdvisorConfidenceEngine | None = None,
        explainability_engine: AdvisorExplainabilityEngine | None = None,
    ) -> None:
        self.transaction_sizing_engine = (
            transaction_sizing_engine or TransactionSizingEngine()
        )
        self.action_plan_engine = (
            action_plan_engine or AdvisorActionPlanEngine()
        )
        self.confidence_engine = (
            confidence_engine or AdvisorConfidenceEngine()
        )
        self.explainability_engine = (
            explainability_engine or AdvisorExplainabilityEngine()
        )

    CRITICAL_CASH_PCT = 2.0
    LOW_CASH_PCT = 5.0
    MIN_BUY_SCORE = 70
    MIN_BUY_CONFIDENCE = 60
    MIN_MARGIN_PCT = 5.0

    def build(
        self,
        *,
        portfolio_health: Any | None = None,
        decision_items: Iterable[Any] = (),
        action_plan: Any | None = None,
        market_context: Any | None = None,
        portfolio_summary: Any | None = None,
        positions: Iterable[Any] = (),
    ) -> PortfolioAdvisorReport:
        items = self._items(decision_items)
        recommendations: list[AdvisorRecommendation] = []

        health_recommendations = self._health_recommendations(
            portfolio_health
        )
        recommendations.extend(health_recommendations)

        market_recommendation = self._market_recommendation(
            market_context
        )
        if market_recommendation is not None:
            recommendations.append(market_recommendation)

        breadth_recommendation = self._market_breadth_recommendation(
            market_context
        )
        if breadth_recommendation is not None:
            recommendations.append(breadth_recommendation)

        regime_recommendation = self._market_regime_recommendation(
            market_context
        )
        if regime_recommendation is not None:
            recommendations.append(regime_recommendation)

        blocking = self._buy_blocking_issue(
            portfolio_health,
            market_context,
        )

        opportunity = self._best_opportunity(
            items=items,
            action_plan=action_plan,
            blocking_issue=blocking,
            market_context=market_context,
        )
        if opportunity is not None:
            recommendations.append(opportunity)

        risk = self._largest_risk(
            portfolio_health=portfolio_health,
            items=items,
        )
        if risk is not None:
            recommendations.append(risk)

        recommendations = self._deduplicate(recommendations)
        recommendations.sort(
            key=lambda item: (
                -item.priority,
                item.category,
                item.affected_ticker,
                item.source_code,
            )
        )

        selected_opportunity = next(
            (
                item
                for item in recommendations
                if item.category == "OPPORTUNITY"
            ),
            None,
        )
        selected_risk = next(
            (
                item
                for item in recommendations
                if item.category == "RISK"
            ),
            None,
        )
        strategy = self._strategy_of_the_day(
            portfolio_health=portfolio_health,
            market_context=market_context,
            recommendations=recommendations,
            opportunity=selected_opportunity,
            risk=selected_risk,
        )

        transaction_sizing = self._transaction_sizing(
            opportunity=selected_opportunity,
            decision_items=items,
            portfolio_health=portfolio_health,
            portfolio_summary=portfolio_summary,
            positions=positions,
            market_context=market_context,
        )
        action_plan_steps = self.action_plan_engine.build(
            transaction_sizing=transaction_sizing,
            market_context=market_context,
        )
        advisor_confidence = self.confidence_engine.build(
            primary=strategy,
            opportunity=selected_opportunity,
            portfolio_health=portfolio_health,
            market_context=market_context,
            transaction_sizing=transaction_sizing,
        )

        advisor_explainability = self.explainability_engine.build(
            primary=strategy,
            opportunity=selected_opportunity,
            risk=selected_risk,
            portfolio_health=portfolio_health,
            market_context=market_context,
            transaction_sizing=transaction_sizing,
            advisor_confidence=advisor_confidence,
        )

        narrative = build_advisor_narrative(
            strategy=strategy,
            opportunity=selected_opportunity,
            risk=selected_risk,
            portfolio_health=portfolio_health,
            market_context=market_context,
        )

        return PortfolioAdvisorReport(
            headline=narrative.headline,
            summary=narrative.summary,
            primary=strategy,
            opportunity=selected_opportunity,
            risk=selected_risk,
            recommendations=tuple(recommendations),
            transaction_sizing=transaction_sizing,
            action_plan_steps=action_plan_steps,
            advisor_confidence=advisor_confidence,
            advisor_explainability=advisor_explainability,
        )

    def _transaction_sizing(
        self,
        *,
        opportunity: AdvisorRecommendation | None,
        decision_items: list[Any],
        portfolio_health: Any | None,
        portfolio_summary: Any | None,
        positions: Iterable[Any],
        market_context: Any | None,
    ) -> TransactionSizing | None:
        if opportunity is None:
            return None

        ticker = opportunity.affected_ticker
        decision = next(
            (
                item
                for item in decision_items
                if self._text(
                    self._read(item, "ticker", default="")
                ).upper() == ticker
            ),
            None,
        )
        if decision is None:
            return None

        portfolio_value = self._read(
            portfolio_health,
            "portfolio_value",
            default=None,
        )
        if portfolio_value is None:
            positions_value = self._read(
                portfolio_summary,
                "portfolio_value",
                default=0.0,
            )
            cash = self._read(
                portfolio_summary,
                "available_cash",
                default=0.0,
            )
            portfolio_value = self._number(positions_value) + self._number(cash)
        else:
            cash = self._read(
                portfolio_health,
                "cash",
                default=self._read(
                    portfolio_summary,
                    "available_cash",
                    default=0.0,
                ),
            )

        return self.transaction_sizing_engine.build(
            ticker=ticker,
            current_price=self._read(
                decision,
                "current_price",
                default=0.0,
            ),
            score=self._read(decision, "score", default=0),
            confidence=self._read(
                decision,
                "confidence",
                default=0,
            ),
            risk=self._read(
                decision,
                "risk",
                default="UNKNOWN",
            ),
            portfolio_value=portfolio_value,
            available_cash=cash,
            positions=positions,
            market_regime=self._read(
                market_context,
                "regime",
                default=None,
            ),
            blocking_reason=opportunity.blocking_issue,
        )

    def _strategy_of_the_day(
        self,
        *,
        portfolio_health: Any | None,
        market_context: Any | None,
        recommendations: list[AdvisorRecommendation],
        opportunity: AdvisorRecommendation | None,
        risk: AdvisorRecommendation | None,
    ) -> AdvisorRecommendation | None:
        """Buduje zalecenie wykonawcze niezależne od diagnozy ryzyka."""

        by_code = {
            item.source_code: item
            for item in recommendations
            if item.source_code
        }

        preferred_codes = (
            "BUILD_CASH_BUFFER",
            "MARKET_AVOID",
            "REDUCE_PORTFOLIO_RISK",
            "MARKET_DEFENSIVE",
            "MARKET_REGIME_PANIC",
            "MARKET_REGIME_CORRECTION",
            "MARKET_REGIME_DISTRIBUTION",
            "MARKET_BREADTH_NEGATIVE",
            "REDUCE_CONCENTRATION",
            "COMPLETE_SECTOR_DATA",
            "DIVERSIFY_SECTORS",
            "DIVERSIFY_MARKETS",
            "DIVERSIFY_CURRENCIES",
            "DEPLOY_EXCESS_CASH",
        )
        source = next(
            (
                by_code[code]
                for code in preferred_codes
                if code in by_code
            ),
            None,
        )

        if source is not None:
            return self._strategy_from_recommendation(source)

        if opportunity is not None and not opportunity.blocking_issue:
            return AdvisorRecommendation(
                priority=opportunity.priority,
                category="STRATEGY",
                title=(
                    f"Rozważ realizację planu dla "
                    f"{opportunity.affected_ticker}"
                ),
                summary=opportunity.summary,
                reason=opportunity.reason,
                action=opportunity.action,
                expected_impact=opportunity.expected_impact,
                affected_ticker=opportunity.affected_ticker,
                confidence=opportunity.confidence,
                blocking_issue="",
                source_code="STRATEGY_FROM_OPPORTUNITY",
            )

        if risk is not None:
            return AdvisorRecommendation(
                priority=risk.priority,
                category="STRATEGY",
                title=self._strategy_title_for_risk(risk.source_code),
                summary=(
                    risk.action
                    or "Najpierw ogranicz wskazane ryzyko portfela."
                ),
                reason=risk.reason or risk.summary,
                action=risk.action,
                expected_impact=risk.expected_impact,
                affected_ticker=risk.affected_ticker,
                confidence=risk.confidence,
                blocking_issue="",
                source_code=(
                    f"STRATEGY_{risk.source_code}"
                    if risk.source_code
                    else "STRATEGY_FROM_RISK"
                ),
            )

        return None

    def _strategy_from_recommendation(
        self,
        source: AdvisorRecommendation,
    ) -> AdvisorRecommendation:
        title = {
            "BUILD_CASH_BUFFER": (
                "Odbuduj bufor gotówkowy przed kolejnymi zakupami"
            ),
            "REDUCE_PORTFOLIO_RISK": (
                "Najpierw zmniejsz łączne ryzyko portfela"
            ),
            "REDUCE_CONCENTRATION": (
                f"Nie zwiększaj pozycji {source.affected_ticker}"
                if source.affected_ticker
                else "Najpierw zmniejsz koncentrację portfela"
            ),
            "COMPLETE_SECTOR_DATA": (
                "Uzupełnij dane sektorowe przed kolejną oceną"
            ),
            "DIVERSIFY_SECTORS": (
                "Kieruj nowe środki do słabiej reprezentowanych sektorów"
            ),
            "DIVERSIFY_MARKETS": (
                "Stopniowo zwiększ dywersyfikację rynkową"
            ),
            "DIVERSIFY_CURRENCIES": (
                "Stopniowo zwiększ dywersyfikację walutową"
            ),
            "DEPLOY_EXCESS_CASH": (
                "Rozpocznij kontrolowane wykorzystanie nadwyżki gotówki"
            ),
            "MARKET_AVOID": (
                "Wstrzymaj nowe zakupy do czasu stabilizacji rynku"
            ),
            "MARKET_DEFENSIVE": (
                "Ogranicz nowe zakupy i zmniejsz wielkość transz"
            ),
            "MARKET_SELECTIVE": (
                "Kupuj wyłącznie najwyżej ocenione okazje"
            ),
            "MARKET_FAVORABLE": (
                "Realizuj najlepsze plany bez przekraczania limitów ryzyka"
            ),
            "MARKET_BREADTH_NEGATIVE": (
                "Ogranicz nowe zakupy przy szerokiej słabości rynku"
            ),
            "MARKET_BREADTH_POSITIVE": (
                "Wykorzystuj tylko najlepsze okazje potwierdzone przez rynek"
            ),
            "MARKET_REGIME_PANIC": (
                "Chroń gotówkę i wstrzymaj standardowe zakupy"
            ),
            "MARKET_REGIME_CORRECTION": (
                "Ogranicz zakupy do małych transz w czasie korekty"
            ),
            "MARKET_REGIME_DISTRIBUTION": (
                "Zmniejsz ekspozycję i obserwuj dystrybucję"
            ),
        }.get(source.source_code, source.title)

        return AdvisorRecommendation(
            priority=source.priority,
            category="STRATEGY",
            title=title,
            summary=source.action or source.summary,
            reason=source.reason,
            action=source.action,
            expected_impact=source.expected_impact,
            affected_ticker=source.affected_ticker,
            confidence=source.confidence,
            blocking_issue="",
            source_code=f"STRATEGY_{source.source_code}",
        )

    @staticmethod
    def _strategy_title_for_risk(code: str) -> str:
        return {
            "LOW_CASH": (
                "Wstrzymaj nowe zakupy i odbuduj bufor gotówkowy"
            ),
            "HIGH_PORTFOLIO_RISK": (
                "Nie zwiększaj ekspozycji do czasu obniżenia ryzyka"
            ),
            "CONCENTRATED_POSITION": (
                "Nie zwiększaj największej pozycji portfela"
            ),
            "SECTOR_CONCENTRATION": (
                "Nie zwiększaj dominującego sektora"
            ),
            "MARKET_CONCENTRATION": (
                "Nowe środki kieruj poza dominujący rynek"
            ),
            "CURRENCY_CONCENTRATION": (
                "Nowe środki kieruj poza dominującą walutę"
            ),
            "SECTOR_DATA_MISSING": (
                "Uzupełnij dane sektorowe przed kolejnymi decyzjami"
            ),
        }.get(code, "Najpierw ogranicz największe ryzyko portfela")

    def _market_recommendation(
        self,
        market_context: Any | None,
    ) -> AdvisorRecommendation | None:
        if market_context is None:
            return None

        environment = self._text(
            self._read(
                market_context,
                "buying_environment",
                default="UNKNOWN",
            )
        ).upper()
        phase = self._text(
            self._read(
                market_context,
                "market_phase",
                default="UNKNOWN",
            )
        ).upper()
        confidence = self._score(
            self._read(
                market_context,
                "confidence",
                default=0,
            )
        )
        summary = self._text(
            self._read(
                market_context,
                "summary",
                default="",
            )
        )
        benchmark = self._text(
            self._read(
                market_context,
                "benchmark",
                default="",
            )
        ).upper()

        definitions = {
            "FAVORABLE": {
                "priority": 45,
                "title": "Otoczenie rynku sprzyja zakupom",
                "action": (
                    "Realizuj tylko najlepsze gotowe plany i nadal "
                    "przestrzegaj limitów pozycji oraz gotówki."
                ),
                "impact": 2,
                "code": "MARKET_FAVORABLE",
            },
            "SELECTIVE": {
                "priority": 60,
                "title": "Rynek wymaga selektywnych zakupów",
                "action": (
                    "Kupuj selektywnie — wyłącznie najwyżej ocenione "
                    "okazje z odpowiednim marginesem bezpieczeństwa."
                ),
                "impact": 0,
                "code": "MARKET_SELECTIVE",
            },
            "DEFENSIVE": {
                "priority": 88,
                "title": "Przejdź na defensywny tryb zakupów",
                "action": (
                    "Ogranicz liczbę nowych zakupów i stosuj "
                    "mniejsze transze do czasu poprawy rynku."
                ),
                "impact": 5,
                "code": "MARKET_DEFENSIVE",
            },
            "AVOID": {
                "priority": 96,
                "title": "Wstrzymaj nowe zakupy do stabilizacji rynku",
                "action": (
                    "Chroń gotówkę i nie otwieraj nowych pozycji, "
                    "dopóki rynek nie wyjdzie z fazy napięcia."
                ),
                "impact": 8,
                "code": "MARKET_AVOID",
            },
        }
        definition = definitions.get(environment)
        if definition is None:
            return None

        reason_parts = [
            part
            for part in (
                f"Faza rynku: {phase}" if phase else "",
                f"benchmark: {benchmark}" if benchmark else "",
                summary,
            )
            if part
        ]

        return AdvisorRecommendation(
            priority=definition["priority"],
            category="MARKET",
            title=definition["title"],
            summary=summary or definition["action"],
            reason=". ".join(reason_parts).rstrip(".") + ".",
            action=definition["action"],
            expected_impact=definition["impact"],
            affected_ticker="",
            confidence=confidence,
            blocking_issue="",
            source_code=definition["code"],
        )

    def _market_breadth_recommendation(
        self,
        market_context: Any | None,
    ) -> AdvisorRecommendation | None:
        breadth = self._read(
            market_context,
            "breadth",
            default=None,
        )
        if breadth is None:
            return None

        state = self._text(
            self._read(breadth, "state", default="UNKNOWN")
        ).upper()
        confidence = self._score(
            self._read(breadth, "confidence", default=0)
        )
        summary = self._text(
            self._read(breadth, "summary", default="")
        )

        if state == "BROAD_STRENGTH":
            return AdvisorRecommendation(
                priority=50,
                category="MARKET",
                title="Szerokość rynku potwierdza trend",
                summary=summary,
                reason=summary,
                action=(
                    "Preferuj najlepsze gotowe plany, ponieważ wzrost "
                    "jest potwierdzany przez szeroki rynek."
                ),
                expected_impact=2,
                affected_ticker="",
                confidence=confidence,
                blocking_issue="",
                source_code="MARKET_BREADTH_POSITIVE",
            )

        if state == "NARROW_STRENGTH":
            return AdvisorRecommendation(
                priority=62,
                category="MARKET",
                title="Wzrost rynku pozostaje wąski",
                summary=summary,
                reason=summary,
                action=(
                    "Zachowaj selektywność i nie zwiększaj automatycznie "
                    "wielkości nowych pozycji."
                ),
                expected_impact=1,
                affected_ticker="",
                confidence=confidence,
                blocking_issue="",
                source_code="MARKET_BREADTH_NARROW",
            )

        if state == "BROAD_WEAKNESS":
            return AdvisorRecommendation(
                priority=86,
                category="MARKET",
                title="Szeroka słabość rynku wymaga ostrożności",
                summary=summary,
                reason=summary,
                action=(
                    "Ogranicz nowe zakupy i stosuj mniejsze transze, "
                    "dopóki szerokość rynku się nie poprawi."
                ),
                expected_impact=6,
                affected_ticker="",
                confidence=confidence,
                blocking_issue="",
                source_code="MARKET_BREADTH_NEGATIVE",
            )

        return None

    def _market_regime_recommendation(
        self,
        market_context: Any | None,
    ) -> AdvisorRecommendation | None:
        regime = self._read(
            market_context,
            "regime",
            default=None,
        )
        if regime is None:
            return None

        regime_name = self._text(
            self._read(regime, "regime", default="UNKNOWN")
        ).upper()
        confidence = self._score(
            self._read(regime, "confidence", default=0)
        )
        summary = self._text(
            self._read(regime, "summary", default="")
        )
        buy_policy = self._text(
            self._read(regime, "buy_policy", default="")
        )
        position_size = max(
            0,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "position_size_pct",
                        default=50,
                    )
                ),
            ),
        )
        exposure = max(
            0,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "recommended_exposure_pct",
                        default=50,
                    )
                ),
            ),
        )
        cash_min = max(
            0,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "cash_target_min_pct",
                        default=25,
                    )
                ),
            ),
        )
        cash_max = max(
            cash_min,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "cash_target_max_pct",
                        default=40,
                    )
                ),
            ),
        )

        priority_by_regime = {
            "STRONG_BULL": 48,
            "HEALTHY_BULL": 52,
            "NARROW_BULL": 62,
            "SIDEWAYS": 66,
            "DISTRIBUTION": 84,
            "CORRECTION": 90,
            "PANIC": 96,
            "UNKNOWN": 55,
        }
        impact_by_regime = {
            "STRONG_BULL": 2,
            "HEALTHY_BULL": 2,
            "NARROW_BULL": 3,
            "SIDEWAYS": 3,
            "DISTRIBUTION": 6,
            "CORRECTION": 8,
            "PANIC": 10,
            "UNKNOWN": 2,
        }

        if regime_name not in priority_by_regime:
            return None

        return AdvisorRecommendation(
            priority=priority_by_regime[regime_name],
            category="MARKET",
            title=f"Polityka reżimu: {regime_name}",
            summary=summary,
            reason=(
                f"Zalecana ekspozycja {exposure}%, standardowa transza "
                f"{position_size}%, docelowa gotówka {cash_min}–{cash_max}%."
            ),
            action=buy_policy,
            expected_impact=impact_by_regime[regime_name],
            affected_ticker="",
            confidence=confidence,
            blocking_issue="",
            source_code=f"MARKET_REGIME_{regime_name}",
        )

    def _health_recommendations(
        self,
        portfolio_health: Any | None,
    ) -> list[AdvisorRecommendation]:
        if portfolio_health is None:
            return []

        result: list[AdvisorRecommendation] = []
        raw = self._items(
            self._read(
                portfolio_health,
                "recommendations",
                default=[],
            )
        )

        for source in raw:
            code = self._text(
                self._read(source, "code", default="")
            ).upper()
            if not code:
                continue

            base_priority = self._score(
                self._read(source, "priority", default=0)
            )
            title = self._text(
                self._read(source, "title", default=code)
            )
            action = self._text(
                self._read(source, "action", default="")
            )
            reason = self._text(
                self._read(source, "reason", default="")
            )
            ticker = self._ticker(
                self._read(source, "ticker", default="")
            )

            category = (
                "RISK"
                if code in {
                    "REDUCE_PORTFOLIO_RISK",
                    "REDUCE_CONCENTRATION",
                }
                else "PORTFOLIO"
            )

            result.append(
                AdvisorRecommendation(
                    priority=base_priority,
                    category=category,
                    title=title,
                    summary=action or reason,
                    reason=reason,
                    action=action,
                    expected_impact=self._impact_for_code(code),
                    affected_ticker=ticker,
                    confidence=90,
                    blocking_issue="",
                    source_code=code,
                )
            )

        return result

    def _best_opportunity(
        self,
        *,
        items: list[Any],
        action_plan: Any | None,
        blocking_issue: str,
        market_context: Any | None,
    ) -> AdvisorRecommendation | None:
        candidates = [
            item
            for item in items
            if self._recommendation(item) == "BUY"
        ]
        if not candidates:
            return None

        ranked = sorted(
            candidates,
            key=self._opportunity_rank,
            reverse=True,
        )
        item = ranked[0]

        ticker = self._ticker(
            self._read(item, "ticker", default="")
        )
        score = self._score(
            self._read(item, "score", default=0)
        )
        confidence = self._score(
            self._read(item, "confidence", default=0)
        )
        margin = self._optional_float(
            self._read(
                item,
                "margin_of_safety_pct",
                default=None,
            )
        )
        risk = self._text(
            self._read(item, "risk", default="UNKNOWN")
        ).upper()

        plan = (
            action_plan
            if self._ticker(
                self._read(action_plan, "ticker", default="")
            ) == ticker
            else None
        )
        status = self._text(
            self._read(plan, "status", default="")
        ).upper()

        plan_block = ""
        if status in {"BLOCKED", "INCOMPLETE"}:
            plan_block = (
                "Plan działania nie jest gotowy."
                if status == "INCOMPLETE"
                else "Plan działania jest zablokowany."
            )

        effective_block = blocking_issue or plan_block

        if effective_block:
            return AdvisorRecommendation(
                priority=84,
                category="OPPORTUNITY",
                title=f"Obserwuj {ticker}, ale nie kupuj teraz",
                summary=(
                    f"{ticker} pozostaje najlepszą okazją, "
                    "lecz zakup jest obecnie wstrzymany."
                ),
                reason=self._opportunity_reason(
                    ticker=ticker,
                    score=score,
                    confidence=confidence,
                    margin=margin,
                    risk=risk,
                    status=status,
                ),
                action=(
                    "Usuń problem blokujący, a następnie ponownie "
                    "sprawdź plan działania."
                ),
                expected_impact=0,
                affected_ticker=ticker,
                confidence=confidence,
                blocking_issue=effective_block,
                source_code="BLOCKED_OPPORTUNITY",
            )

        if (
            score < self.MIN_BUY_SCORE
            or confidence < self.MIN_BUY_CONFIDENCE
        ):
            return None

        priority = min(
            99,
            70
            + max(0, score - 70) // 2
            + max(0, confidence - 60) // 5
            + (
                5
                if margin is not None
                and margin >= self.MIN_MARGIN_PCT
                else 0
            )
            + (5 if status == "READY" else 0),
        )

        opportunity = AdvisorRecommendation(
            priority=priority,
            category="OPPORTUNITY",
            title=f"Najlepsza okazja: {ticker}",
            summary=(
                f"{ticker} ma najwyższy łączny potencjał "
                "spośród aktualnych decyzji kupna."
            ),
            reason=self._opportunity_reason(
                ticker=ticker,
                score=score,
                confidence=confidence,
                margin=margin,
                risk=risk,
                status=status,
            ),
            action=(
                "Zrealizuj wyłącznie zgodnie z gotowym planem "
                "wejścia i limitem ryzyka."
            ),
            expected_impact=self._opportunity_impact(
                score=score,
                margin=margin,
                status=status,
            ),
            affected_ticker=ticker,
            confidence=confidence,
            blocking_issue="",
            source_code="BEST_OPPORTUNITY",
        )
        opportunity = self._adjust_opportunity_for_market(
            opportunity,
            market_context,
        )
        opportunity = self._adjust_opportunity_for_breadth(
            opportunity,
            market_context,
        )
        return self._adjust_opportunity_for_regime(
            opportunity,
            market_context,
        )

    def _adjust_opportunity_for_market(
        self,
        opportunity: AdvisorRecommendation,
        market_context: Any | None,
    ) -> AdvisorRecommendation:
        environment = self._text(
            self._read(
                market_context,
                "buying_environment",
                default="UNKNOWN",
            )
        ).upper()

        if environment == "FAVORABLE":
            return replace(
                opportunity,
                priority=min(99, opportunity.priority + 2),
                expected_impact=min(
                    10,
                    opportunity.expected_impact + 1,
                ),
                action=(
                    opportunity.action
                    + " Otoczenie rynku wspiera realizację planu."
                ),
            )

        if environment == "SELECTIVE":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 3),
                action=(
                    "Realizuj tylko wtedy, gdy spółka pozostaje "
                    "wśród najwyżej ocenionych okazji i plan jest gotowy."
                ),
            )

        if environment == "DEFENSIVE":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 12),
                expected_impact=max(
                    0,
                    opportunity.expected_impact - 2,
                ),
                action=(
                    "Jeżeli plan nadal jest ważny, zastosuj mniejszą "
                    "transzę i zachowaj większy bufor gotówkowy."
                ),
            )

        return opportunity

    def _adjust_opportunity_for_breadth(
        self,
        opportunity: AdvisorRecommendation,
        market_context: Any | None,
    ) -> AdvisorRecommendation:
        breadth = self._read(
            market_context,
            "breadth",
            default=None,
        )
        state = self._text(
            self._read(breadth, "state", default="UNKNOWN")
        ).upper()

        if state == "BROAD_STRENGTH":
            return replace(
                opportunity,
                priority=min(99, opportunity.priority + 10),
                expected_impact=min(
                    10,
                    opportunity.expected_impact + 1,
                ),
                action=(
                    opportunity.action
                    + " Szerokość rynku potwierdza siłę trendu."
                ),
            )

        if state == "NARROW_STRENGTH":
            return replace(
                opportunity,
                priority=min(99, opportunity.priority + 4),
                action=(
                    opportunity.action
                    + " Trend jest jednak wąski, dlatego zachowaj "
                    "selektywność i standardową wielkość transzy."
                ),
            )

        if state == "BROAD_WEAKNESS":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 15),
                expected_impact=max(
                    0,
                    opportunity.expected_impact - 1,
                ),
                action=(
                    "Większość rynku pozostaje słaba. Jeżeli plan nadal "
                    "jest ważny, ogranicz wielkość transzy i wymagaj "
                    "dodatkowego potwierdzenia."
                ),
            )

        return opportunity

    def _adjust_opportunity_for_regime(
        self,
        opportunity: AdvisorRecommendation,
        market_context: Any | None,
    ) -> AdvisorRecommendation:
        regime = self._read(
            market_context,
            "regime",
            default=None,
        )
        if regime is None:
            return opportunity

        regime_name = self._text(
            self._read(regime, "regime", default="UNKNOWN")
        ).upper()
        position_size = max(
            0,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "position_size_pct",
                        default=50,
                    )
                ),
            ),
        )
        exposure = max(
            0,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "recommended_exposure_pct",
                        default=50,
                    )
                ),
            ),
        )
        cash_min = max(
            0,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "cash_target_min_pct",
                        default=25,
                    )
                ),
            ),
        )
        cash_max = max(
            cash_min,
            min(
                100,
                self._score(
                    self._read(
                        regime,
                        "cash_target_max_pct",
                        default=40,
                    )
                ),
            ),
        )
        buy_policy = self._text(
            self._read(regime, "buy_policy", default="")
        )

        if regime_name == "STRONG_BULL":
            return replace(
                opportunity,
                priority=min(99, opportunity.priority + 3),
                expected_impact=min(
                    10,
                    opportunity.expected_impact + 1,
                ),
                action=(
                    opportunity.action
                    + f" Reżim STRONG_BULL dopuszcza {position_size}% "
                    "standardowej transzy."
                ),
            )

        if regime_name == "HEALTHY_BULL":
            return replace(
                opportunity,
                action=(
                    opportunity.action
                    + f" Reżim HEALTHY_BULL sugeruje {position_size}% "
                    "standardowej transzy."
                ),
            )

        if regime_name == "NARROW_BULL":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 5),
                expected_impact=max(
                    0,
                    opportunity.expected_impact - 1,
                ),
                action=(
                    f"Zastosuj około {position_size}% standardowej transzy. "
                    f"{buy_policy}"
                ),
            )

        if regime_name == "SIDEWAYS":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 8),
                expected_impact=max(
                    0,
                    opportunity.expected_impact - 1,
                ),
                action=(
                    f"Zastosuj około {position_size}% standardowej transzy "
                    "i podziel zakup na etapy. "
                    f"{buy_policy}"
                ),
            )

        if regime_name == "DISTRIBUTION":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 18),
                expected_impact=max(
                    0,
                    opportunity.expected_impact - 2,
                ),
                action=(
                    f"Ogranicz transzę do około {position_size}%. "
                    f"Utrzymuj gotówkę w przedziale {cash_min}–{cash_max}%. "
                    f"{buy_policy}"
                ),
            )

        if regime_name == "CORRECTION":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 25),
                expected_impact=max(
                    0,
                    opportunity.expected_impact - 3,
                ),
                action=(
                    f"Dopuszczalna jest najwyżej około {position_size}% "
                    "standardowej transzy, wyłącznie dla wyjątkowo mocnego "
                    f"planu. {buy_policy}"
                ),
            )

        if regime_name == "PANIC":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 35),
                title=(
                    f"Obserwuj {opportunity.affected_ticker}, "
                    "ale nie realizuj standardowego zakupu"
                ),
                summary=(
                    opportunity.summary
                    + " Reżim PANIC blokuje standardową realizację."
                ),
                action=(
                    f"Wstrzymaj standardowy zakup. Reżim dopuszcza jedynie "
                    f"wyjątkową transzę do {position_size}% po dodatkowym "
                    "potwierdzeniu."
                ),
                expected_impact=0,
                blocking_issue=(
                    "Reżim PANIC: standardowe zakupy są wstrzymane; "
                    f"zalecana ekspozycja wynosi {exposure}%."
                ),
                source_code="BLOCKED_REGIME_OPPORTUNITY",
            )

        if regime_name == "UNKNOWN":
            return replace(
                opportunity,
                priority=max(0, opportunity.priority - 5),
                action=(
                    f"Brak pełnej klasyfikacji rynku. Ogranicz transzę "
                    f"do około {position_size}% i zachowaj dodatkowy "
                    "bufor bezpieczeństwa."
                ),
            )

        return opportunity

    def _largest_risk(
        self,
        *,
        portfolio_health: Any | None,
        items: list[Any],
    ) -> AdvisorRecommendation | None:
        alerts = self._items(
            self._read(
                portfolio_health,
                "alerts",
                default=[],
            )
        )
        if alerts:
            alert = max(
                alerts,
                key=lambda item: (
                    self._severity_rank(
                        self._read(
                            item,
                            "severity",
                            default="MEDIUM",
                        )
                    ),
                    self._number(
                        self._read(item, "value", default=0)
                    ),
                ),
            )
            code = self._text(
                self._read(alert, "code", default="")
            ).upper()
            title = self._text(
                self._read(alert, "title", default="Ryzyko portfela")
            )
            message = self._text(
                self._read(alert, "message", default="")
            )
            ticker = self._ticker(
                self._read(alert, "ticker", default="")
            )
            severity = self._text(
                self._read(alert, "severity", default="MEDIUM")
            ).upper()

            return AdvisorRecommendation(
                priority=(
                    98
                    if severity == "HIGH"
                    else 82
                ),
                category="RISK",
                title=f"Największe ryzyko: {title}",
                summary=message,
                reason=message,
                action=self._risk_action(code, ticker),
                expected_impact=self._risk_impact(code),
                affected_ticker=ticker,
                confidence=95,
                blocking_issue="",
                source_code=code,
            )

        risky_items = [
            item
            for item in items
            if self._text(
                self._read(item, "risk", default="")
            ).upper() == "HIGH"
        ]
        if not risky_items:
            return None

        item = max(
            risky_items,
            key=lambda value: self._score(
                self._read(value, "priority", default=0)
            ),
        )
        ticker = self._ticker(
            self._read(item, "ticker", default="")
        )
        return AdvisorRecommendation(
            priority=80,
            category="RISK",
            title=f"Wysokie ryzyko: {ticker}",
            summary=(
                f"{ticker} ma wysoki poziom ryzyka w rankingu decyzji."
            ),
            reason=self._text(
                self._read(item, "explanation", default="")
            ),
            action="Nie zwiększaj pozycji bez ponownej kontroli ryzyka.",
            expected_impact=3,
            affected_ticker=ticker,
            confidence=self._score(
                self._read(item, "confidence", default=0)
            ),
            blocking_issue="",
            source_code="HIGH_RISK_DECISION",
        )

    def _buy_blocking_issue(
        self,
        portfolio_health: Any | None,
        market_context: Any | None = None,
    ) -> str:
        environment = self._text(
            self._read(
                market_context,
                "buying_environment",
                default="UNKNOWN",
            )
        ).upper()

        if portfolio_health is None:
            if environment == "AVOID":
                return (
                    "Otoczenie rynkowe jest napięte i nie sprzyja "
                    "otwieraniu nowych pozycji."
                )
            return ""

        cash_pct = self._number(
            self._read(portfolio_health, "cash_pct", default=0)
        )

        if cash_pct < self.CRITICAL_CASH_PCT:
            return (
                "Krytycznie niski poziom wolnej gotówki "
                f"({cash_pct:.2f}% portfela)."
            )

        alerts = {
            self._text(
                self._read(alert, "code", default="")
            ).upper()
            for alert in self._items(
                self._read(
                    portfolio_health,
                    "alerts",
                    default=[],
                )
            )
        }
        if "HIGH_PORTFOLIO_RISK" in alerts:
            return "Łączne ryzyko portfela jest wysokie."

        if environment == "AVOID":
            return (
                "Otoczenie rynkowe jest napięte i nie sprzyja "
                "otwieraniu nowych pozycji."
            )

        return ""

    def _opportunity_rank(self, item: Any) -> tuple[float, ...]:
        score = self._score(
            self._read(item, "score", default=0)
        )
        confidence = self._score(
            self._read(item, "confidence", default=0)
        )
        buy_strength = self._score(
            self._read(item, "buy_strength", default=0)
        )
        margin = self._optional_float(
            self._read(
                item,
                "margin_of_safety_pct",
                default=None,
            )
        )
        risk = self._text(
            self._read(item, "risk", default="UNKNOWN")
        ).upper()

        return (
            float(score),
            float(confidence),
            float(buy_strength),
            float(margin if margin is not None else -999),
            float(
                {
                    "LOW": 3,
                    "MEDIUM": 2,
                    "HIGH": 1,
                    "UNKNOWN": 0,
                }.get(risk, 0)
            ),
        )

    def _opportunity_reason(
        self,
        *,
        ticker: str,
        score: int,
        confidence: int,
        margin: float | None,
        risk: str,
        status: str,
    ) -> str:
        parts = [
            f"Score {score}/100",
            f"pewność {confidence}%",
            f"ryzyko {risk or 'UNKNOWN'}",
        ]
        if margin is not None:
            parts.append(f"margines {margin:+.1f}%")
        if status:
            parts.append(f"plan {status}")
        return f"{ticker}: " + ", ".join(parts) + "."

    @staticmethod
    def _impact_for_code(code: str) -> int:
        return {
            "BUILD_CASH_BUFFER": 8,
            "REDUCE_PORTFOLIO_RISK": 10,
            "REDUCE_CONCENTRATION": 6,
            "COMPLETE_SECTOR_DATA": 0,
            "DIVERSIFY_SECTORS": 6,
            "DIVERSIFY_MARKETS": 4,
            "DIVERSIFY_CURRENCIES": 3,
            "DEPLOY_EXCESS_CASH": 5,
        }.get(code, 2)

    @staticmethod
    def _risk_impact(code: str) -> int:
        return {
            "LOW_CASH": 8,
            "HIGH_PORTFOLIO_RISK": 10,
            "CONCENTRATED_POSITION": 6,
            "SECTOR_CONCENTRATION": 6,
            "MARKET_CONCENTRATION": 4,
            "CURRENCY_CONCENTRATION": 3,
            "SECTOR_DATA_MISSING": 0,
        }.get(code, 3)

    @staticmethod
    def _opportunity_impact(
        *,
        score: int,
        margin: float | None,
        status: str,
    ) -> int:
        impact = 2
        if score >= 85:
            impact += 2
        if margin is not None and margin >= 15:
            impact += 2
        if status == "READY":
            impact += 1
        return min(8, impact)

    @staticmethod
    def _risk_action(code: str, ticker: str) -> str:
        return {
            "LOW_CASH": (
                "Wstrzymaj nowe zakupy i odbuduj bufor gotówkowy."
            ),
            "HIGH_PORTFOLIO_RISK": (
                "Nie zwiększaj ekspozycji i zaplanuj redukcję ryzyka."
            ),
            "CONCENTRATED_POSITION": (
                f"Nie zwiększaj pozycji {ticker}."
                if ticker
                else "Nie zwiększaj największej pozycji."
            ),
            "SECTOR_CONCENTRATION": (
                "Nowe zakupy kieruj do innych sektorów."
            ),
            "MARKET_CONCENTRATION": (
                "Rozważ stopniową dywersyfikację rynkową."
            ),
            "CURRENCY_CONCENTRATION": (
                "Rozważ stopniową dywersyfikację walutową."
            ),
            "SECTOR_DATA_MISSING": (
                "Uzupełnij sektory przed oceną dywersyfikacji."
            ),
        }.get(code, "Sprawdź źródło ryzyka przed kolejną decyzją.")

    @staticmethod
    def _report_summary(
        *,
        primary: AdvisorRecommendation | None,
        opportunity: AdvisorRecommendation | None,
        risk: AdvisorRecommendation | None,
    ) -> str:
        if primary is None:
            return "System nie wykrył pilnych działań."

        parts = [primary.summary]
        if opportunity is not None:
            ticker = opportunity.affected_ticker or opportunity.title
            if opportunity.blocking_issue:
                parts.append(
                    f"{ticker} pozostaje najlepszą okazją, "
                    "ale zakup jest obecnie zablokowany."
                )
            else:
                parts.append(f"Najlepsza okazja: {ticker}.")
        if risk is not None:
            primary_code = primary.source_code.removeprefix("STRATEGY_")
            if primary_code != risk.source_code:
                parts.append(f"Największe ryzyko: {risk.summary}")
        return " ".join(parts)

    @staticmethod
    def _deduplicate(
        recommendations: Iterable[AdvisorRecommendation],
    ) -> list[AdvisorRecommendation]:
        selected: dict[tuple[str, str], AdvisorRecommendation] = {}
        for item in recommendations:
            key = (
                item.source_code or item.title,
                item.affected_ticker,
            )
            previous = selected.get(key)
            if previous is None or item.priority > previous.priority:
                selected[key] = item
        return list(selected.values())

    @staticmethod
    def _severity_rank(value: Any) -> int:
        return {
            "HIGH": 3,
            "MEDIUM": 2,
            "LOW": 1,
        }.get(str(value or "").strip().upper(), 0)

    @staticmethod
    def _recommendation(item: Any) -> str:
        value = str(
            PortfolioAIAdvisor._read(
                item,
                "recommendation",
                "decision",
                "signal",
                default="",
            )
            or ""
        ).strip().upper()
        return {
            "KUP": "BUY",
            "BUY": "BUY",
            "TRZYMAJ": "HOLD",
            "HOLD": "HOLD",
            "SPRZEDAJ": "SELL",
            "SELL": "SELL",
        }.get(value, value)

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
    def _ticker(value: Any) -> str:
        return str(value or "").strip().upper()

    @staticmethod
    def _text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _number(value: Any) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _score(cls, value: Any) -> int:
        return max(0, min(100, int(round(cls._number(value)))))

    @staticmethod
    def _optional_float(value: Any) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


portfolio_ai_advisor = PortfolioAIAdvisor()
