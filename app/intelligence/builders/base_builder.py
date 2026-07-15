"""
BaseBuilder
===========

Klasa bazowa dla wszystkich builderów
Statusu Dnia.
"""

from abc import ABC, abstractmethod

from app.intelligence.status_item import StatusItem


class BaseBuilder(ABC):
    """Abstrakcyjna klasa bazowa builderów."""

    @abstractmethod
    def build(self) -> list[StatusItem]:
        """
        Zwraca listę komunikatów Statusu Dnia.
        """
        raise NotImplementedError
