"""
Central Decision Engine
=======================

Główny silnik decyzyjny Inwestora 4.0.

Silnik łączy:
- niezależne reguły decyzyjne,
- aktualne pozycje portfela,
- ranking Portfolio Intelligence,
- jeden główny priorytet dnia.

Warstwa interfejsu może nadal korzystać ze starszych pól:
level, score, title, summary, reasons, warnings i next_action.

RC1.15.2a dodaje:
- priority_type,
- focus_ticker,
- focus_reason,
- focus_action,
- confidence,
- portfolio_score.

RC1.30.0a dodaje warstwę wyjaśniania decyzji:
- assistant_summary,
- confidence_label,
- risk_label.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from app.core.services.portfolio_priority import (
    PortfolioPriority,
)
from app.core.services.portfolio_thresholds import (
    PortfolioThresholds,
)
from app.core.services.portfolio_service import (
    PortfolioPosition,
    portfolio_service,
)
from app.core.services.recommendation_level import (
    RecommendationLevel,
)
from app.intelligence.portfolio_intelligence import (
    PortfolioRanking,
    portfolio_intelligence,
)
from app.intelligence.rules.cash_rule import CashRule
from app.intelligence.rules.decision_rule import DecisionRule
from app.intelligence.rules.events_rule import EventsRule
from app.intelligence.rules.orders_rule import OrdersRule
from app.intelligence.rules.risk_rule import RiskRule
from app.intelligence.rule_weight_engine import (
    RuleImpact,
    RuleWeightEngine,
    rule_weight_engine,
)


@dataclass(slots=True)
class DailyRecommendation:
    """Zbiorcza rekomendacja dla Dashboardu."""

    level: str
    score: int
    title: str
    summary: str

    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    next_action: str = ""

    # Pola RC1.15.2a — konkretny priorytet portfelowy.
    priority_type: str = PortfolioPriority.GENERAL
    focus_ticker: str = ""
    focus_reason: str = ""
    focus_action: str = ""
    confidence: int = 0
    portfolio_score: int = 0

    # Pola RC1.30.0a — czytelne wyjaśnienie decyzji.
    assistant_summary: str = ""
    confidence_label: str = "Bardzo niska"
    risk_label: str = "Umiarkowane"

    # RC1.2.0b.3a — ślad surowych i ważonych wyników reguł.
    rule_impacts: tuple[RuleImpact, ...] = ()


class CentralDecisionEngine:
    """Łączy reguły decyzyjne z analizą portfela."""

    def __init__(
        self,
        *,
        portfolio_service_instance: Any | None = None,
        portfolio_intelligence_instance: Any | None = None,
        rules: Sequence[Any] | None = None,
        rule_weight_engine_instance: RuleWeightEngine | None = None,
    ) -> None:
        self.rules = list(rules) if rules is not None else [
            CashRule(),
            RiskRule(),
            EventsRule(),
            OrdersRule(),
            DecisionRule(),
        ]
        self.rule_weight_engine = (
            rule_weight_engine_instance
            or rule_weight_engine
        )

        self.portfolio_service = (
            portfolio_service_instance
            or portfolio_service
        )
        self.portfolio_intelligence = (
            portfolio_intelligence_instance
            or portfolio_intelligence
        )

    def build(
        self,
        *,
        positions: Sequence[PortfolioPosition] | None = None,
        ranking: PortfolioRanking | None = None,
    ) -> DailyRecommendation:
        """Buduje pełną rekomendację dnia."""

        score = 50
        reasons: list[str] = []
        warnings: list[str] = []
        rule_impacts: list[RuleImpact] = []

        for rule in self.rules:
            result = rule.evaluate()
            impact = self.rule_weight_engine.apply(
                getattr(rule, "name", rule.__class__.__name__),
                int(result.score),
            )

            score += impact.weighted_score
            rule_impacts.append(impact)
            reasons.extend(result.reasons)
            warnings.extend(result.warnings)

        score = max(0, min(score, 100))

        level, title = self._build_level(
            score=score,
        )

        portfolio_context = self._build_portfolio_context(
            positions=positions,
            ranking=ranking,
        )

        if portfolio_context["reason"]:
            reasons.append(
                portfolio_context["reason"]
            )

        if portfolio_context["warning"]:
            warnings.append(
                portfolio_context["warning"]
            )

        summary = self._build_summary(
            warnings=warnings,
            reasons=reasons,
            portfolio_context=portfolio_context,
        )

        next_action = self._build_next_action(
            level=level,
            warnings=warnings,
            portfolio_context=portfolio_context,
        )

        confidence = int(
            portfolio_context["confidence"]
        )
        confidence_label = self._build_confidence_label(
            confidence
        )
        risk_label = self._build_risk_label(
            level=level,
            priority_type=str(
                portfolio_context["priority_type"]
            ),
            warnings=warnings,
        )
        assistant_summary = self._build_assistant_summary(
            level=level,
            focus_ticker=str(
                portfolio_context["ticker"]
            ),
            focus_reason=str(
                portfolio_context["reason"]
            ),
            next_action=next_action,
            confidence_label=confidence_label,
            risk_label=risk_label,
        )

        return DailyRecommendation(
            level=level,
            score=score,
            title=title,
            summary=summary,
            reasons=reasons,
            warnings=warnings,
            next_action=next_action,
            priority_type=str(
                portfolio_context["priority_type"]
            ),
            focus_ticker=str(
                portfolio_context["ticker"]
            ),
            focus_reason=str(
                portfolio_context["reason"]
            ),
            focus_action=str(
                portfolio_context["action"]
            ),
            confidence=confidence,
            portfolio_score=int(
                portfolio_context["portfolio_score"]
            ),
            assistant_summary=assistant_summary,
            confidence_label=confidence_label,
            risk_label=risk_label,
            rule_impacts=tuple(rule_impacts),
        )

    @staticmethod
    def _build_level(
        *,
        score: int,
    ) -> tuple[str, str]:
        """Zamienia wynik reguł na poziom rekomendacji."""

        if score >= 75:
            return (
                RecommendationLevel.BUY,
                "Można aktywnie inwestować.",
            )

        if score >= 50:
            return (
                RecommendationLevel.WAIT,
                "Poczekaj na najlepszą okazję.",
            )

        return (
            RecommendationLevel.STOP,
            "Nie zwiększaj ekspozycji.",
        )

    def _build_portfolio_context(
        self,
        *,
        positions: Sequence[PortfolioPosition] | None = None,
        ranking: PortfolioRanking | None = None,
    ) -> dict[str, Any]:
        """
        Buduje konkretny priorytet z Portfolio Intelligence.

        Błąd analizy portfela nie może zatrzymać Dashboardu.
        W takim przypadku silnik zwraca neutralny kontekst.
        """

        empty_context: dict[str, Any] = {
            "priority_type": PortfolioPriority.GENERAL,
            "ticker": "",
            "reason": "",
            "warning": "",
            "action": "",
            "confidence": 0,
            "portfolio_score": 0,
        }

        try:
            if positions is None:
                positions = self.portfolio_service.get_positions()

            if not positions:
                return {
                    **empty_context,
                    "reason": (
                        "Brak otwartych pozycji do analizy "
                        "portfelowej."
                    ),
                    "action": (
                        "Zbuduj listę obserwacyjną przed "
                        "otwarciem pierwszej pozycji."
                    ),
                }

            if ranking is None:
                ranking = (
                    self.portfolio_intelligence.rank_portfolio(
                        positions
                    )
                )

            return self._select_portfolio_priority(
                ranking
            )

        except Exception:
            # Analiza portfelowa jest rozszerzeniem rekomendacji.
            # Jej awaria nie może blokować głównego Dashboardu.
            return {
                **empty_context,
                "reason": (
                    "Szczegółowa analiza portfela jest "
                    "tymczasowo niedostępna."
                ),
                "action": (
                    "Korzystaj z ogólnej oceny reguł i spróbuj "
                    "ponownie po odświeżeniu danych."
                ),
            }

    def _select_portfolio_priority(
        self,
        ranking: Any,
    ) -> dict[str, Any]:
        """Wybiera najważniejszą pozycję całego portfela."""

        portfolio_score = int(
            getattr(ranking, "portfolio_score", 0)
        )

        highest_risk = getattr(
            ranking,
            "highest_risk",
            None,
        )
        weakest_stock = getattr(
            ranking,
            "weakest_stock",
            None,
        )
        best_buy = getattr(
            ranking,
            "best_buy",
            None,
        )

        if (
            highest_risk is not None
            and highest_risk.risk == "HIGH"
        ):
            return {
                "priority_type": PortfolioPriority.RISK,
                "ticker": highest_risk.ticker,
                "reason": (
                    f"{highest_risk.ticker} jest obecnie "
                    "największym źródłem ryzyka w portfelu."
                ),
                "warning": (
                    f"Nie zwiększaj pozycji "
                    f"{highest_risk.ticker} bez ponownej "
                    "oceny ryzyka."
                ),
                "action": (
                    f"Sprawdź udział, wynik i trend pozycji "
                    f"{highest_risk.ticker}."
                ),
                "confidence": int(
                    highest_risk.confidence
                ),
                "portfolio_score": portfolio_score,
            }

        if (
            weakest_stock is not None
            and weakest_stock.score < PortfolioThresholds.WEAK_POSITION_SCORE
        ):
            return {
                "priority_type": PortfolioPriority.REDUCE,
                "ticker": weakest_stock.ticker,
                "reason": (
                    f"{weakest_stock.ticker} ma najniższą "
                    f"ocenę w portfelu: "
                    f"{weakest_stock.score}/100."
                ),
                "warning": (
                    f"Pozycja {weakest_stock.ticker} wymaga "
                    "ponownej analizy."
                ),
                "action": (
                    f"Przeanalizuj utrzymanie lub częściową "
                    f"redukcję pozycji "
                    f"{weakest_stock.ticker}."
                ),
                "confidence": int(
                    weakest_stock.confidence
                ),
                "portfolio_score": portfolio_score,
            }

        if (
            best_buy is not None
            and best_buy.buy_strength >= PortfolioThresholds.STRONG_BUY_STRENGTH
        ):
            return {
                "priority_type": PortfolioPriority.BUY,
                "ticker": best_buy.ticker,
                "reason": (
                    f"{best_buy.ticker} ma najwyższą siłę "
                    f"zakupu: {best_buy.buy_strength}/100."
                ),
                "warning": "",
                "action": (
                    f"Obserwuj {best_buy.ticker} i przygotuj "
                    "zakup dopiero przy odpowiednim poziomie "
                    "wejścia."
                ),
                "confidence": int(
                    best_buy.confidence
                ),
                "portfolio_score": portfolio_score,
            }

        if best_buy is not None:
            return {
                "priority_type": PortfolioPriority.WATCH,
                "ticker": best_buy.ticker,
                "reason": (
                    f"{best_buy.ticker} jest najwyżej ocenionym "
                    "kandydatem do obserwacji, ale sygnał zakupu "
                    "nie jest jeszcze wystarczająco silny."
                ),
                "warning": "",
                "action": (
                    f"Monitoruj {best_buy.ticker} i poczekaj "
                    "na potwierdzenie sygnału."
                ),
                "confidence": int(
                    best_buy.confidence
                ),
                "portfolio_score": portfolio_score,
            }

        return {
            "priority_type": "GENERAL",
            "ticker": "",
            "reason": str(
                getattr(
                    ranking,
                    "priority",
                    "Brak jednoznacznego priorytetu portfela.",
                )
            ),
            "warning": "",
            "action": (
                "Monitoruj portfel i zachowaj dyscyplinę."
            ),
            "confidence": 0,
            "portfolio_score": portfolio_score,
        }

    @staticmethod
    def _build_confidence_label(
        confidence: int,
    ) -> str:
        """Zamienia liczbową pewność analizy na czytelną etykietę."""

        confidence = max(0, min(int(confidence), 100))

        if confidence >= 90:
            return "Bardzo wysoka"

        if confidence >= 75:
            return "Wysoka"

        if confidence >= 55:
            return "Średnia"

        if confidence >= 35:
            return "Niska"

        return "Bardzo niska"

    @staticmethod
    def _build_risk_label(
        *,
        level: str,
        priority_type: str,
        warnings: list[str],
    ) -> str:
        """Buduje opis ryzyka z faktycznych sygnałów rekomendacji."""

        if (
            priority_type == PortfolioPriority.RISK
            or level == RecommendationLevel.STOP
        ):
            return "Wysokie"

        if (
            priority_type == PortfolioPriority.REDUCE
            or warnings
        ):
            return "Podwyższone"

        if (
            priority_type == PortfolioPriority.BUY
            and level == RecommendationLevel.BUY
        ):
            return "Niskie"

        return "Umiarkowane"

    @staticmethod
    def _build_assistant_summary(
        *,
        level: str,
        focus_ticker: str,
        focus_reason: str,
        next_action: str,
        confidence_label: str,
        risk_label: str,
    ) -> str:
        """Składa krótkie wyjaśnienie decyzji w naturalnym języku."""

        ticker = focus_ticker.strip()
        reason = focus_reason.strip().rstrip(".")
        action = next_action.strip()

        if ticker:
            opening = (
                f"Dzisiaj największą uwagę warto poświęcić "
                f"spółce {ticker}."
            )
        elif level == RecommendationLevel.BUY:
            opening = (
                "Warunki pozwalają dziś aktywnie szukać "
                "okazji inwestycyjnych."
            )
        elif level == RecommendationLevel.STOP:
            opening = (
                "Dzisiejsze warunki przemawiają za ochroną "
                "kapitału i ograniczeniem nowych decyzji."
            )
        else:
            opening = (
                "Dzisiejsza sytuacja wymaga cierpliwości i "
                "selektywnego podejścia."
            )

        parts = [opening]

        if reason:
            parts.append(f"{reason}.")

        parts.append(
            f"Pewność analizy jest {confidence_label.lower()}, "
            f"a ryzyko oceniono jako {risk_label.lower()}."
        )

        if action:
            parts.append(action)

        return " ".join(parts)

    @staticmethod
    def _build_summary(
        *,
        warnings: list[str],
        reasons: list[str],
        portfolio_context: dict[str, Any],
    ) -> str:
        """Wybiera najważniejszy komunikat rekomendacji."""

        if warnings:
            return warnings[0]

        focus_reason = str(
            portfolio_context.get("reason", "")
        ).strip()

        if focus_reason:
            return focus_reason

        if reasons:
            return reasons[0]

        return "Brak wystarczających danych do oceny."

    def _build_next_action(
        self,
        *,
        level: str,
        warnings: list[str],
        portfolio_context: dict[str, Any],
    ) -> str:
        """Wyznacza jedną najważniejszą czynność na dziś."""

        warnings_text = " ".join(warnings).lower()

        if (
            "raport" in warnings_text
            or "wyniki" in warnings_text
        ):
            return (
                "Sprawdź najbliższy raport spółki przed "
                "zwiększeniem ekspozycji."
            )

        if "częściową redukcję" in warnings_text:
            return (
                "Przejrzyj pozycje wskazane do częściowej "
                "redukcji."
            )

        if "nie zwiększaj" in warnings_text:
            return (
                "Nie dokupuj wskazanych pozycji i sprawdź "
                "ich sytuację w Centrum Decyzji."
            )

        if "zleceń" in warnings_text:
            return (
                "Przejrzyj aktywne zlecenia i sprawdź "
                "zarezerwowaną gotówkę."
            )

        if "ryzyko" in warnings_text:
            return (
                "Sprawdź koncentrację portfela i ogranicz "
                "największe źródła ryzyka."
            )

        portfolio_action = str(
            portfolio_context.get("action", "")
        ).strip()

        if portfolio_action:
            return portfolio_action

        if level == RecommendationLevel.BUY:
            return (
                "Wybierz najwyżej ocenioną okazję i przygotuj "
                "pierwszą transzę zakupu."
            )

        if level == RecommendationLevel.WAIT:
            return (
                "Zachowaj gotówkę i poczekaj na lepszy poziom "
                "wejścia."
            )

        return (
            "Nie otwieraj nowych pozycji do czasu poprawy "
            "warunków."
        )


central_decision_engine = CentralDecisionEngine()
