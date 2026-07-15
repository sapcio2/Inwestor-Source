"""
Status Builder
==============

Buduje listę komunikatów Statusu Dnia.

Klasa odpowiada za zebranie informacji
z różnych modułów systemu.

PriorityEngine zajmuje się wyłącznie
ustaleniem ich ważności.
"""

from app.intelligence.status_item import StatusItem
from app.intelligence.builders.portfolio_builder import PortfolioBuilder


class StatusBuilder:
    """Buduje listę komunikatów dla Priority Engine."""

    def build(self) -> list[StatusItem]:
        """
        Buduje Status Dnia.

        Kolejne sprinty będą dokładały następne buildery.
        """

        items: list[StatusItem] = []

        items.extend(
            PortfolioBuilder().build()
        )

        items.append(
            StatusItem(
                level="INFO",
                title="Status dnia",
                message="Brak zdarzeń wymagających uwagi.",
                priority=5,
            )
        )

        return items


