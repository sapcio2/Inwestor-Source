"""
Portfolio Service
Inwestor 4.0 RC1

Jedyny punkt dostępu do informacji o portfelu.
"""

from dataclasses import dataclass

from app.database.db import connect
from app.portfolio.positions import valued_positions
from app.portfolio.cash import cash_summary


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
    Serwis udostępniający podsumowanie portfela.
    """

    def get_summary(self) -> PortfolioSummary:
        """
        Zwraca podsumowanie aktualnych pozycji z bazy danych.
        """

        connection = connect()

        try:
            positions = valued_positions(connection)
            cash = cash_summary(connection)

            portfolio_value = sum(
                float(position["value_pln"])
                for position in positions
            )

            portfolio_profit = sum(
                float(position["unrealized_pln"])
                for position in positions
            )

            return PortfolioSummary(
                portfolio_value=portfolio_value,
                portfolio_profit=portfolio_profit,
                portfolio_score=0,
                available_cash=cash.available,
                positions=len(positions),
            )
        finally:
            connection.close()


portfolio_service = PortfolioService()
