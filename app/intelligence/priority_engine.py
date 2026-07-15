"""
Priority Engine
===============

Serce Inwestora 4.0.

Silnik nie podejmuje decyzji inwestycyjnych.
Jego zadaniem jest ustalenie, które informacje
wymagają uwagi użytkownika.
"""

from app.intelligence.status_item import StatusItem


class PriorityEngine:
    """Buduje uporządkowany Status Dnia."""

    def __init__(self):
        self.items: list[StatusItem] = []

    def add_item(self, item: StatusItem) -> None:
        """Dodaje komunikat do Statusu Dnia."""

        self.items.append(item)

    def get_items(self) -> list[StatusItem]:
        """Zwraca komunikaty uporządkowane według priorytetu."""

        return sorted(
            self.items,
            key=lambda item: item.priority,
            reverse=True,
        )

    def build_status(self) -> dict:
        """Buduje zbiorczy status dnia dla interfejsu."""

        items = self.get_items()

        if not items:
            return {
                "status": "OK",
                "message": "Brak zdarzeń wymagających uwagi.",
                "items": [],
            }

        highest_level = self._highest_level(items)

        return {
            "status": highest_level,
            "message": self._summary_message(items),
            "items": items,
        }

    @staticmethod
    def _highest_level(items: list[StatusItem]) -> str:
        """Zwraca najwyższy poziom ważności."""

        level_order = {
            "OK": 0,
            "INFO": 1,
            "WARNING": 2,
            "CRITICAL": 3,
        }

        return max(
            items,
            key=lambda item: level_order[item.level],
        ).level

    @staticmethod
    def _summary_message(items: list[StatusItem]) -> str:
        """Tworzy krótki komunikat podsumowujący."""

        count = len(items)

        if count == 1:
            return "Jedna sprawa wymaga uwagi."

        return f"{count} sprawy wymagają uwagi."
