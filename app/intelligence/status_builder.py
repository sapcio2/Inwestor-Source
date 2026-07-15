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


class StatusBuilder:
    """Buduje listę komunikatów dla Priority Engine."""

    def build(self) -> list[StatusItem]:
        """
        Buduje Status Dnia.

        Na razie zwraca dane testowe.
        W kolejnych sprintach będą one
        pochodziły z modułów aplikacji.
        """

        return [
            StatusItem(
                level="OK",
                title="Portfel",
                message="Portfel w normie.",
                priority=10,
            ),
            StatusItem(
                level="INFO",
                title="Status dnia",
                message="Brak zdarzeń wymagających uwagi.",
                priority=5,
            ),
        ]
