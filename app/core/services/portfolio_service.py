"""
Portfolio Service
Inwestor 4.0 RC1

Jedyny punkt dostępu do informacji o portfelu.
"""

from dataclasses import dataclass


@dataclass
class PortfolioSummary:
    portfolio_value: float = 0.0
    portfolio_profit: float = 0.0
    portfolio_score: int = 0

    available_cash: float = 0.0

    positions: int = 0

    currency: str = "PLN"


class PortfolioService:
    """
    W przyszłości ten serwis będzie pobierał dane
    z istniejących modułów 3.10.
    """

    def get_summary(self) -> PortfolioSummary:
        """
        Zwraca podsumowanie portfela.

        RC1:
        zwraca dane testowe.
        """

        return PortfolioSummary(
            portfolio_value=0,
            portfolio_profit=0,
            portfolio_score=0,
            available_cash=0,
            positions=0,
        )


portfolio_service = PortfolioService()
