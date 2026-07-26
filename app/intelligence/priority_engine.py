"""
Priority Engine
===============

Serce Inwestora 4.0.

Silnik nie podejmuje decyzji inwestycyjnych.
Jego zadaniem jest ustalenie, które informacje
wymagają uwagi użytkownika.
"""

from app.intelligence.status_builder import StatusBuilder
from app.intelligence.status_item import DashboardStatus, StatusItem


class PriorityEngine:
    """Buduje uporządkowany Status Dnia."""

    def __init__(self, status_builder: StatusBuilder | None = None):
        self.status_builder = status_builder or StatusBuilder()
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

    def build_status(self) -> DashboardStatus:
        """Buduje zbiorczy status dnia dla interfejsu."""

        built_items = self.status_builder.build()

        items = sorted(
            [*built_items, *self.get_items()],
            key=lambda item: item.priority,
            reverse=True,
        )

        if not items:
            return DashboardStatus(
                status="OK",
                message="Brak zdarzeń wymagających uwagi.",
                items=(),
            )

        attention_items = [
            item
            for item in items
            if item.level in {"WARNING", "CRITICAL"}
        ]

        if not attention_items:
            return DashboardStatus(
                status="OK",
                message="Brak zdarzeń wymagających uwagi.",
                items=tuple(items),
            )

        highest_level = self._highest_level(attention_items)

        return DashboardStatus(
            status=highest_level,
            message=self._summary_message(attention_items),
            items=tuple(items),
        )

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
