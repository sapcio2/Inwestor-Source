"""
Recommendation Service
======================

Buduje prostą rekomendację dnia na podstawie
stanu gotówki i środków zablokowanych.

Nie podejmuje decyzji inwestycyjnych.
Przedstawia użytkownikowi informacje pomocne
przy planowaniu kolejnych działań.
"""

from dataclasses import dataclass

from app.database.db import connect
from app.portfolio.cash import cash_summary


@dataclass(frozen=True, slots=True)
class Recommendation:
    """Pojedyncza rekomendacja prezentowana na dashboardzie."""

    level: str
    title: str
    message: str
    action: str

    cash_total: float
    cash_available: float
    cash_reserved: float


class RecommendationService:
    """Buduje rekomendację na podstawie dostępnej gotówki."""

    def get_recommendation(self) -> Recommendation:
        conn = connect()

        try:
            cash = cash_summary(conn)
        finally:
            conn.close()

        return self._build_cash_recommendation(
            total=cash.total,
            available=cash.available,
            reserved=cash.reserved,
        )

    @staticmethod
    def _build_cash_recommendation(
        total: float,
        available: float,
        reserved: float,
    ) -> Recommendation:
        if available <= 0:
            return Recommendation(
                level="WARNING",
                title="Brak wolnej gotówki",
                message=(
                    "Cała gotówka jest obecnie wykorzystana "
                    "lub zarezerwowana przez aktywne zlecenia."
                ),
                action=(
                    "Przed dodaniem kolejnego zakupu sprawdź "
                    "aktywne zlecenia i dostępne saldo rachunku."
                ),
                cash_total=total,
                cash_available=available,
                cash_reserved=reserved,
            )

        if reserved > available:
            return Recommendation(
                level="INFO",
                title="Większość gotówki jest zablokowana",
                message=(
                    f"Do wykorzystania pozostaje {available:,.2f} PLN, "
                    f"a {reserved:,.2f} PLN jest zarezerwowane "
                    "przez aktywne zlecenia."
                ),
                action=(
                    "Nie zwiększaj nowych zleceń bez sprawdzenia, "
                    "czy obecne limity zakupów nadal są aktualne."
                ),
                cash_total=total,
                cash_available=available,
                cash_reserved=reserved,
            )

        if available >= 10_000:
            return Recommendation(
                level="INFO",
                title="Dostępna gotówka inwestycyjna",
                message=(
                    f"Na rachunkach dostępne jest {available:,.2f} PLN "
                    "niezablokowanej gotówki."
                ),
                action=(
                    "Sprawdź plan zakupów i rozważ realizację "
                    "najwyżej ocenionego limitu zakupowego."
                ),
                cash_total=total,
                cash_available=available,
                cash_reserved=reserved,
            )

        return Recommendation(
            level="OK",
            title="Gotówka pod kontrolą",
            message=(
                f"Na rachunkach dostępne jest {available:,.2f} PLN, "
                "a poziom rezerwacji nie wymaga pilnej interwencji."
            ),
            action=(
                "Obserwuj aktywne limity zakupowe i zachowaj "
                "rezerwę na kolejne okazje."
            ),
            cash_total=total,
            cash_available=available,
            cash_reserved=reserved,
        )


recommendation_service = RecommendationService()
