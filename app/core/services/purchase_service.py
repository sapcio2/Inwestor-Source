"""
Purchase Service
================

Udostępnia plan wykorzystania dostępnej gotówki
dla dashboardu Inwestora 4.0.

Serwis nie zawiera logiki inwestycyjnej.
Korzysta z build_cash_plan().
"""

from app.database.db import connect
from app.decision.action_planner import build_cash_plan
from app.core.services.portfolio_service import portfolio_service


class PurchaseService:
    """Udostępnia plan zakupów dla dashboardu."""

    def get_purchase_plan(self) -> dict:
        """Buduje aktualny plan wykorzystania gotówki."""

        connection = connect()

        try:
            summary = portfolio_service.get_summary()

            return build_cash_plan(
                connection=connection,
                available_cash=summary.available_cash,
                reserve_pct=25.0,
                max_position_pct=12.0,
            )

        finally:
            connection.close()


purchase_service = PurchaseService()
