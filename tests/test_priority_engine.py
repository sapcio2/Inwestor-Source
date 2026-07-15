"""Testy Priority Engine dla Inwestora 4.0."""

import unittest

from app.intelligence.priority_engine import PriorityEngine
from app.intelligence.status_item import StatusItem


class PriorityEngineTests(unittest.TestCase):
    def test_default_status_is_ok(self):
        engine = PriorityEngine()

        result = engine.build_status()

        self.assertEqual(result["status"], "OK")
        self.assertEqual(
            result["message"],
            "Brak zdarzeń wymagających uwagi.",
        )
        self.assertEqual(result["items"], [])

    def test_adds_and_sorts_items_by_priority(self):
        engine = PriorityEngine()

        low_priority = StatusItem(
            level="INFO",
            title="Wyniki",
            message="Raport za 5 dni.",
            priority=30,
        )
        high_priority = StatusItem(
            level="WARNING",
            title="Ryzyko",
            message="Pozycja przekroczyła limit.",
            priority=80,
        )

        engine.add_item(low_priority)
        engine.add_item(high_priority)

        result = engine.build_status()

        self.assertEqual(result["status"], "WARNING")
        self.assertEqual(
            result["message"],
            "2 sprawy wymagają uwagi.",
        )
        self.assertEqual(
            result["items"],
            [high_priority, low_priority],
        )

    def test_single_item_uses_singular_message(self):
        engine = PriorityEngine()
        engine.add_item(
            StatusItem(
                level="INFO",
                title="Dywidenda",
                message="Odcięcie dywidendy za 2 dni.",
                priority=40,
            )
        )

        result = engine.build_status()

        self.assertEqual(
            result["message"],
            "Jedna sprawa wymaga uwagi.",
        )


if __name__ == "__main__":
    unittest.main()
