"""
Ocena aktywnych zleceń i zarezerwowanej gotówki.
"""

from app.core.services.order_status import OrderStatus
from app.database.db import connect

from .base_rule import BaseRule, RuleResult


class OrdersRule(BaseRule):
    """Ocenia liczbę aktywnych zleceń i wartość rezerwacji."""

    name = "Orders"

    def evaluate(self):
        result = RuleResult()
        connection = connect()

        try:
            row = connection.execute(
                """
                SELECT
                    COUNT(*) AS active_count,
                    COALESCE(SUM(reserved_amount), 0) AS reserved_total
                FROM pending_orders
                WHERE UPPER(COALESCE(status, '')) = ?
                """,
                (OrderStatus.ACTIVE,),
            ).fetchone()
        finally:
            connection.close()

        active_count = int(row["active_count"] or 0)
        reserved_total = float(row["reserved_total"] or 0.0)

        if active_count == 0:
            result.score += 5
            result.reasons.append(
                "Brak aktywnych zleceń oczekujących."
            )
            return result

        result.reasons.append(
            (
                f"Masz {active_count} aktywnych zleceń "
                f"o wartości {reserved_total:,.2f} PLN."
            )
        )

        if active_count >= 6:
            result.score -= 15
            result.warnings.append(
                "Duża liczba aktywnych zleceń wymaga przeglądu."
            )
        elif active_count >= 3:
            result.score -= 8
            result.warnings.append(
                "Kilka zleceń oczekuje już na realizację."
            )
        else:
            result.score -= 3

        if reserved_total >= 50_000:
            result.score -= 15
            result.warnings.append(
                (
                    f"W aktywnych zleceniach zarezerwowano "
                    f"{reserved_total:,.2f} PLN."
                )
            )
        elif reserved_total >= 20_000:
            result.score -= 8
            result.warnings.append(
                (
                    f"Znaczna kwota jest zarezerwowana: "
                    f"{reserved_total:,.2f} PLN."
                )
            )

        return result
