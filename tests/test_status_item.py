"""Testy modelu StatusItem."""

import unittest

from app.intelligence.status_item import StatusItem


class StatusItemTests(unittest.TestCase):
    def test_creates_valid_status_item(self):
        item = StatusItem(
            level="WARNING",
            title="Dywidenda",
            message="Za 2 dni odcięcie dywidendy.",
            source="CalendarService",
            action="Sprawdź strategię.",
            priority=70,
        )

        self.assertEqual(item.level, "WARNING")
        self.assertEqual(item.title, "Dywidenda")
        self.assertEqual(item.priority, 70)

    def test_rejects_empty_title(self):
        with self.assertRaises(ValueError):
            StatusItem(
                level="INFO",
                title="",
                message="Komunikat testowy.",
            )

    def test_rejects_invalid_priority(self):
        with self.assertRaises(ValueError):
            StatusItem(
                level="INFO",
                title="Test",
                message="Komunikat testowy.",
                priority=101,
            )


if __name__ == "__main__":
    unittest.main()
