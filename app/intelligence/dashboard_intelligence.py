"""
Dashboard Intelligence
======================

Jeden punkt dostępu do danych potrzebnych przez Centrum Dowodzenia.

DashboardIntelligence nie zawiera logiki interfejsu użytkownika.
Jego zadaniem jest:

- pobranie aktualnego podsumowania portfela,
- pobranie pozycji,
- zbudowanie rankingu Portfolio Intelligence,
- pobranie planu zakupów,
- zbudowanie rekomendacji dnia,
- zbudowanie Statusu Dnia,
- zwrócenie jednego spójnego modelu DashboardData.

Awaria pojedynczego źródła danych nie może zatrzymać całego
Dashboardu. Informacje o takich błędach są dostępne w polu
DashboardData.errors.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from time import monotonic
from typing import Any

from app.core.services.portfolio_service import (
    PortfolioPosition,
    PortfolioSummary,
    portfolio_service,
)
from app.core.services.purchase_service import purchase_service
from app.core.services.decision_service import (
    DashboardDecision,
    decision_service,
)
from app.core.services.events_service import (
    DashboardEvent,
    events_service,
)
from app.intelligence.central_decision_engine import (
    CentralDecisionEngine,
    DailyRecommendation,
)
from app.intelligence.action_recommendation_engine import (
    ActionRecommendation,
    ActionRecommendationEngine,
)
from app.core.services.watchlist_service import watchlist_service
from app.intelligence.portfolio_intelligence import (
    PortfolioRanking,
    portfolio_intelligence,
)
from app.intelligence.priority_engine import PriorityEngine
from app.intelligence.status_item import DashboardStatus
from app.intelligence.decision_item_builder import (
    DecisionItem,
    DecisionItemBuilder,
)
from app.intelligence.portfolio_health_engine import (
    PortfolioHealth,
    PortfolioHealthEngine,
)
from app.intelligence.portfolio_ai_advisor import (
    PortfolioAdvisorReport,
    PortfolioAIAdvisor,
)
from app.intelligence.market_context_engine import (
    MarketContext,
    MarketContextEngine,
)
from app.market.market_context_adapter import (
    MarketContextDataAdapter,
)


@dataclass(frozen=True, slots=True)
class DashboardData:
    """Kompletny zestaw danych dla Centrum Dowodzenia."""

    summary: PortfolioSummary | None = None
    positions: tuple[PortfolioPosition, ...] = ()
    ranking: PortfolioRanking | None = None

    purchase_plan: dict[str, Any] = field(default_factory=dict)
    recommendation: DailyRecommendation | None = None
    action_recommendation: ActionRecommendation | None = None
    decision_items: tuple[DecisionItem, ...] = ()
    portfolio_health: PortfolioHealth | None = None
    ai_advisor: PortfolioAdvisorReport | None = None
    market_context: MarketContext | None = None
    decisions: tuple[DashboardDecision, ...] = ()
    events: tuple[DashboardEvent, ...] = ()
    status: DashboardStatus | None = None

    errors: tuple[str, ...] = ()

    @property
    def is_complete(self) -> bool:
        """Informuje, czy wszystkie źródła zostały odczytane."""

        return not self.errors


class DashboardIntelligence:
    """
    Agreguje dane potrzebne przez wszystkie widgety Dashboardu.

    Zależności można wstrzyknąć podczas testów. Domyślnie klasa
    korzysta z rzeczywistych serwisów aplikacji.
    """

    def __init__(
        self,
        *,
        portfolio_service_instance: Any | None = None,
        portfolio_intelligence_instance: Any | None = None,
        purchase_service_instance: Any | None = None,
        decision_engine_instance: Any | None = None,
        action_recommendation_engine_instance: Any | None = None,
        decision_item_builder_instance: Any | None = None,
        portfolio_health_engine_instance: Any | None = None,
        portfolio_ai_advisor_instance: Any | None = None,
        market_context_engine_instance: Any | None = None,
        market_context_adapter_instance: Any | None = None,
        decision_service_instance: Any | None = None,
        events_service_instance: Any | None = None,
        priority_engine_instance: Any | None = None,
    ) -> None:
        self.portfolio_service = (
            portfolio_service_instance
            or portfolio_service
        )
        self.portfolio_intelligence = (
            portfolio_intelligence_instance
            or portfolio_intelligence
        )
        self.purchase_service = (
            purchase_service_instance
            or purchase_service
        )
        self.decision_engine = (
            decision_engine_instance
            or CentralDecisionEngine()
        )
        self.action_recommendation_engine = (
            action_recommendation_engine_instance
            or ActionRecommendationEngine(
                purchase_service_instance=self.purchase_service,
                watchlist_service_instance=watchlist_service,
            )
        )
        self.decision_item_builder = (
            decision_item_builder_instance
            or DecisionItemBuilder(
                watchlist_service_instance=watchlist_service,
            )
        )
        self.portfolio_health_engine = (
            portfolio_health_engine_instance
            or PortfolioHealthEngine()
        )
        self.portfolio_ai_advisor = (
            portfolio_ai_advisor_instance
            or PortfolioAIAdvisor()
        )
        self.market_context_engine = (
            market_context_engine_instance
            or MarketContextEngine()
        )
        self.market_context_adapter = (
            market_context_adapter_instance
            or MarketContextDataAdapter()
        )
        self.decision_service = (
            decision_service_instance
            or decision_service
        )
        self.events_service = (
            events_service_instance
            or events_service
        )
        self.priority_engine = (
            priority_engine_instance
            or PriorityEngine()
        )

        self._cache: DashboardData | None = None
        self._cache_timestamp = 0.0
        self._cache_ttl = 1.5

    def build(
        self,
        *,
        force_refresh: bool = False,
    ) -> DashboardData:
        """Buduje aktualny, odporny na błędy model Dashboardu."""

        now = monotonic()

        if (
            not force_refresh
            and self._cache is not None
            and now - self._cache_timestamp < self._cache_ttl
        ):
            return self._cache

        errors: list[str] = []

        summary: PortfolioSummary | None = None
        positions: list[PortfolioPosition] = []
        ranking: PortfolioRanking | None = None
        purchase_plan: dict[str, Any] = {}
        recommendation: DailyRecommendation | None = None
        action_recommendation: ActionRecommendation | None = None
        decision_items: tuple[DecisionItem, ...] = ()
        portfolio_health: PortfolioHealth | None = None
        ai_advisor: PortfolioAdvisorReport | None = None
        market_context: MarketContext | None = None
        decisions: list[DashboardDecision] = []
        events: list[DashboardEvent] = []
        status: DashboardStatus | None = None

        try:
            summary = self.portfolio_service.get_summary()
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="portfolio_summary",
                    error=exc,
                )
            )

        try:
            positions = list(
                self.portfolio_service.get_positions()
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="portfolio_positions",
                    error=exc,
                )
            )

        try:
            portfolio_health = self.portfolio_health_engine.evaluate(
                positions=positions,
                cash=self._available_cash(summary),
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="portfolio_health",
                    error=exc,
                )
            )

        if positions:
            try:
                ranking = (
                    self.portfolio_intelligence.rank_portfolio(
                        positions
                    )
                )
            except Exception as exc:
                errors.append(
                    self._format_error(
                        source="portfolio_ranking",
                        error=exc,
                    )
                )

        try:
            purchase_plan = dict(
                self.purchase_service.get_purchase_plan(
                    summary=summary,
                    positions=positions,
                    ranking=ranking,
                )
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="purchase_plan",
                    error=exc,
                )
            )

        try:
            recommendation = self.decision_engine.build(
                positions=positions,
                ranking=ranking,
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="daily_recommendation",
                    error=exc,
                )
            )

        focus_ticker = str(
            getattr(
                recommendation,
                "focus_ticker",
                "",
            )
            or ""
        ).strip().upper()

        if focus_ticker:
            try:
                action_recommendation = (
                    self.action_recommendation_engine.build(
                        focus_ticker,
                        summary=summary,
                        positions=positions,
                        ranking=ranking,
                        daily_recommendation=recommendation,
                        purchase_plan=purchase_plan,
                    )
                )
            except Exception as exc:
                errors.append(
                    self._format_error(
                        source="action_recommendation",
                        error=exc,
                    )
                )

        try:
            decisions = list(
                self.decision_service.get_decisions(
                    limit=15,
                )
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="dashboard_decisions",
                    error=exc,
                )
            )

        try:
            decision_items = self.decision_item_builder.build(
                decisions=decisions,
                ranking=ranking,
                positions=positions,
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="decision_items",
                    error=exc,
                )
            )

        try:
            market_context_inputs = self.market_context_adapter.load()
            market_context = self.market_context_engine.build(
                **market_context_inputs
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="market_context",
                    error=exc,
                )
            )

        try:
            ai_advisor = self.portfolio_ai_advisor.build(
                portfolio_health=portfolio_health,
                decision_items=decision_items,
                action_plan=action_recommendation,
                market_context=market_context,
                portfolio_summary=summary,
                positions=positions,
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="portfolio_ai_advisor",
                    error=exc,
                )
            )

        try:
            events = list(
                self.events_service.get_upcoming_events(
                    limit=20,
                    days_to=60,
                    holdings_only=False,
                )
            )
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="dashboard_events",
                    error=exc,
                )
            )

        try:
            status = self.priority_engine.build_status()
        except Exception as exc:
            errors.append(
                self._format_error(
                    source="daily_status",
                    error=exc,
                )
            )

        dashboard_data = DashboardData(
            summary=summary,
            positions=tuple(positions),
            ranking=ranking,
            purchase_plan=purchase_plan,
            recommendation=recommendation,
            action_recommendation=action_recommendation,
            decision_items=decision_items,
            portfolio_health=portfolio_health,
            ai_advisor=ai_advisor,
            market_context=market_context,
            decisions=tuple(decisions),
            events=tuple(events),
            status=status,
            errors=tuple(errors),
        )

        self._cache = dashboard_data
        self._cache_timestamp = monotonic()

        return dashboard_data

    def invalidate_cache(self) -> None:
        """Usuwa zapisany wynik kolejnego odświeżenia Dashboardu."""

        self._cache = None
        self._cache_timestamp = 0.0

    @staticmethod
    def _available_cash(
        summary: PortfolioSummary | None,
    ) -> float:
        """Zwraca wolną gotówkę używaną przez Portfolio Health."""

        if summary is None:
            return 0.0

        try:
            return max(
                0.0,
                float(
                    getattr(
                        summary,
                        "available_cash",
                        0.0,
                    )
                    or 0.0
                ),
            )
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _format_error(
        *,
        source: str,
        error: Exception,
    ) -> str:
        """Buduje krótki opis błędu konkretnego źródła."""

        return (
            f"{source}: "
            f"{error.__class__.__name__}: {error}"
        )


dashboard_intelligence = DashboardIntelligence()
