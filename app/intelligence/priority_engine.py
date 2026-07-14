"""
Priority Engine
===============

Serce Inwestora 4.0.

Silnik nie podejmuje decyzji inwestycyjnych.

Jego zadaniem jest ustalenie,
które informacje wymagają uwagi użytkownika.
"""


class PriorityEngine:
    """Pierwsza wersja Priority Engine."""

    def __init__(self):
        self.items = []

    def build_status(self):
        """
        Buduje status dnia.

        W przyszłości będzie analizował:
        - portfel,
        - ryzyko,
        - dywidendy,
        - wyniki,
        - alerty,
        - okazje zakupowe.
        """

        return {
            "status": "OK",
            "message": "Brak zdarzeń wymagających uwagi.",
            "items": self.items,
        }
