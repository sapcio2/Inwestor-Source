"""
Purchase Service
================

Udostępnia plan wykorzystania dostępnej gotówki
dla dashboardu Inwestora 4.0.

PurchaseService integruje dwa niezależne źródła danych:

- Action Planner:
  określa, ile akcji kupić i jak wykorzystać gotówkę,

- Portfolio Intelligence:
  wyjaśnia jakość techniczną, siłę zakupu, ryzyko
  oraz powody i ostrzeżenia dotyczące pozycji.

Serwis nie powiela logiki inwestycyjnej. Łączy gotowe wyniki
obu silników według symbolu ticker.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.core.services.portfolio_service import (
    PortfolioPosition,
    PortfolioSummary,
    portfolio_service,
)
from app.database.db import connect
from app.decision.action_planner import build_cash_plan
from app.intelligence.portfolio_intelligence import (
    PortfolioInsight,
    PortfolioRanking,
    portfolio_intelligence,
)


@dataclass(slots=True)
class PurchaseRecommendation:
    """Typowana rekomendacja zakupu wykorzystywana przez warstwę UI."""

    ticker: str
    name: str

    quantity: int
    shares: int

    amount: float
    amount_pln: float

    projected_weight: float

    action: str
    signal: str

    technical_score: int | None
    buy_strength: int

    risk: str
    recommendation: str

    reasons: list[str]
    warnings: list[str]


    def as_dict(self) -> dict:
        """Zwraca reprezentację zgodną z dotychczasowym API PurchaseWidget."""

        return {
            "ticker": self.ticker,
            "name": self.name,
            "quantity": self.quantity,
            "shares": self.shares,
            "amount": self.amount,
            "amount_pln": self.amount_pln,
            "projected_weight": self.projected_weight,
            "action": self.action,
            "signal": self.signal,
            "technical_score": self.technical_score,
            "buy_strength": self.buy_strength,
            "risk": self.risk,
            "recommendation": self.recommendation,
            "reasons": list(self.reasons),
            "warnings": list(self.warnings),
        }


class PurchaseService:
    """Udostępnia rozszerzony plan zakupów dla dashboardu."""

    def get_purchase_plan(
        self,
        *,
        summary: PortfolioSummary | None = None,
        positions: Sequence[PortfolioPosition] | None = None,
        ranking: PortfolioRanking | None = None,
    ) -> dict:
        """
        Buduje aktualny plan wykorzystania gotówki.

        Podstawowy plan pochodzi z Action Plannera. Każdy jego
        wiersz jest następnie wzbogacany o analizę przygotowaną
        przez Portfolio Intelligence.

        Gotowe dane portfela mogą zostać przekazane przez
        DashboardIntelligence. Brakujące dane są pobierane
        samodzielnie, dzięki czemu zachowana jest zgodność
        z dotychczasowym sposobem użycia serwisu.
        """

        if summary is None:
            summary = portfolio_service.get_summary()

        connection = connect()

        try:
            purchase_plan = build_cash_plan(
                connection=connection,
                available_cash=summary.available_cash,
                reserve_pct=25.0,
                max_position_pct=12.0,
            )
        finally:
            connection.close()

        if ranking is None:
            if positions is None:
                positions = portfolio_service.get_positions()

            ranking = portfolio_intelligence.rank_portfolio(
                positions,
            )

        insights_by_ticker = {
            insight.ticker.strip().upper(): insight
            for insight in ranking.insights
        }

        enriched_rows = []
        recommendations: list[PurchaseRecommendation] = []

        for row in purchase_plan.get("rows", []):
            enriched_row = dict(row)

            ticker = str(
                enriched_row.get("ticker", "")
            ).strip().upper()

            insight = insights_by_ticker.get(ticker)

            self._add_intelligence_data(
                row=enriched_row,
                insight=insight,
            )

            enriched_rows.append(enriched_row)

            recommendations.append(
                PurchaseRecommendation(
                    ticker=ticker,
                    name=str(enriched_row.get("name", "")),
                    quantity=int(
                        enriched_row.get("quantity", 0)
                    ),
                    shares=int(
                        enriched_row.get("shares", 0)
                    ),
                    amount=float(
                        enriched_row.get("amount", 0.0)
                    ),
                    amount_pln=float(
                        enriched_row.get(
                            "amount_pln",
                            enriched_row.get("amount", 0.0),
                        )
                    ),
                    projected_weight=float(
                        enriched_row.get(
                            "projected_weight",
                            0.0,
                        )
                    ),
                    action=str(
                        enriched_row.get(
                            "action",
                            "OBSERWUJ",
                        )
                    ),
                    signal=str(
                        enriched_row.get(
                            "signal",
                            "",
                        )
                    ),
                    technical_score=enriched_row.get(
                        "technical_score"
                    ),
                    buy_strength=int(
                        enriched_row.get(
                            "buy_strength",
                            0,
                        )
                    ),
                    risk=str(
                        enriched_row.get(
                            "risk",
                            "UNKNOWN",
                        )
                    ),
                    recommendation=str(
                        enriched_row.get(
                            "recommendation",
                            "",
                        )
                    ),
                    reasons=list(
                        enriched_row.get(
                            "reasons",
                            [],
                        )
                    ),
                    warnings=list(
                        enriched_row.get(
                            "warnings",
                            [],
                        )
                    ),
                )
            )

        purchase_plan["rows"] = enriched_rows
        purchase_plan["recommendations"] = recommendations
        purchase_plan["portfolio_score"] = ranking.portfolio_score
        purchase_plan["portfolio_priority"] = ranking.priority

        return purchase_plan

    @staticmethod
    def _add_intelligence_data(
        *,
        row: dict,
        insight: PortfolioInsight | None,
    ) -> None:
        """
        Dodaje dane Portfolio Intelligence do pojedynczego
        wiersza planu zakupów.

        Gdy dla tickera nie ma analizy, zwracane są bezpieczne
        wartości domyślne. Dzięki temu dotychczasowy interfejs
        pozostaje zgodny z nowym modelem danych.
        """

        if insight is None:
            row.update(
                {
                    "technical_score": None,
                    "buy_strength": 0,
                    "risk": "UNKNOWN",
                    "recommendation": "BRAK ANALIZY",
                    "reasons": [],
                    "warnings": [
                        "Brak analizy Portfolio Intelligence."
                    ],
                }
            )
            return

        row.update(
            {
                "technical_score": insight.technical_score,
                "buy_strength": insight.buy_strength,
                "risk": insight.risk,
                "recommendation": insight.recommendation,
                "reasons": list(insight.reasons),
                "warnings": list(insight.warnings),
            }
        )


purchase_service = PurchaseService()
