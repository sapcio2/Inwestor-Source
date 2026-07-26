"""
Model komunikatu Statusu Dnia.

Obiekt StatusItem opisuje pojedynczą informację,
która może wymagać uwagi użytkownika.
"""

from dataclasses import dataclass
from typing import Literal


StatusLevel = Literal["CRITICAL", "WARNING", "INFO", "OK"]


@dataclass(frozen=True, slots=True)
class DashboardStatus:
    """Zbiorczy status dnia przekazywany do Dashboardu."""

    status: StatusLevel
    message: str
    items: tuple["StatusItem", ...] = ()


@dataclass(frozen=True, slots=True)
class StatusItem:
    """Pojedynczy komunikat wygenerowany przez Priority Engine."""

    level: StatusLevel
    title: str
    message: str
    source: str = ""
    action: str = ""
    priority: int = 0

    def __post_init__(self):
        if not self.title.strip():
            raise ValueError("Tytuł komunikatu nie może być pusty.")

        if not self.message.strip():
            raise ValueError("Treść komunikatu nie może być pusta.")

        if not 0 <= self.priority <= 100:
            raise ValueError("Priorytet musi mieścić się w zakresie 0–100.")
