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


@dataclass(slots=True)
class PortfolioPosition:
    """Ujednolicona pozycja portfela dla warstwy analitycznej."""

    account_number: str
    account_type: str

    ticker: str
    name: str
    market: str
    currency: str

    shares: float
    average_price: float
    current_price: float

    value_pln: float
    unrealized_pln: float
    profit_loss_pct: float
    position_weight: float

    sector: str
    liquidity_risk: str
    quote_time: str


class PortfolioService:
    """
    Serwis udostępniający podsumowanie portfela.
    """


    def get_positions(self) -> list[PortfolioPosition]:
        """
        Zwraca aktualne pozycje portfela w ujednoliconym formacie.

        Udział pozycji jest liczony względem łącznej wartości
        wszystkich otwartych pozycji.
        """

        connection = connect()

        try:
            raw_positions = valued_positions(connection)

            portfolio_value = sum(
                float(position["value_pln"])
                for position in raw_positions
            )

            positions: list[PortfolioPosition] = []

            for position in raw_positions:
                value_pln = float(position["value_pln"])

                if portfolio_value > 0:
                    position_weight = (
                        value_pln / portfolio_value
                    ) * 100
                else:
                    position_weight = 0.0

                positions.append(
                    PortfolioPosition(
                        account_number=str(
                            position["account_number"]
                        ),
                        account_type=str(
                            position["account_type"]
                        ),
                        ticker=str(position["ticker"]),
                        name=str(position["name"]),
                        market=str(position["market"]),
                        currency=str(position["currency"]),
                        shares=float(position["shares"]),
                        average_price=float(
                            position["avg_price"]
                        ),
                        current_price=float(
                            position["current_price"]
                        ),
                        value_pln=value_pln,
                        unrealized_pln=float(
                            position["unrealized_pln"]
                        ),
                        profit_loss_pct=float(
                            position["return_pct"]
                        ),
                        position_weight=position_weight,
                        sector=str(position["sector"]),
                        liquidity_risk=str(
                            position["liquidity_risk"]
                        ),
                        quote_time=str(
                            position["quote_time"]
                        ),
                    )
                )

            return positions
        finally:
            connection.close()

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
