"""
PortfolioBuilder
================

Buduje komunikaty dotyczące portfela.
"""

from app.core.services.portfolio_service import PortfolioService
from app.intelligence.builders.base_builder import BaseBuilder
from app.intelligence.status_item import StatusItem


class PortfolioBuilder(BaseBuilder):
    """Buduje komunikaty dotyczące portfela."""

    def __init__(self, portfolio_service: PortfolioService | None = None):
        self.portfolio_service = portfolio_service or PortfolioService()

    def build(self) -> list[StatusItem]:
        summary = self.portfolio_service.get_summary()

        return [
            StatusItem(
                level="OK",
                title="Portfel",
                message=(
                    f"Wartość portfela: "
                    f"{summary.portfolio_value:.2f} {summary.currency}"
                ),
                priority=10,
            ),
            StatusItem(
                level="INFO",
                title="Pozycje",
                message=f"Liczba pozycji: {summary.positions}",
                priority=5,
            ),
        ]
