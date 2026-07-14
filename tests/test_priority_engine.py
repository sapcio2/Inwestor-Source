"""Testy Priority Engine dla Inwestora 4.0."""

import unittest

from app.intelligence.priority_engine import PriorityEngine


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

    def test_status_contains_required_fields(self):
        engine = PriorityEngine()

        result = engine.build_status()

        self.assertIn("status", result)
        self.assertIn("message", result)
        self.assertIn("items", result)


if __name__ == "__main__":
    unittest.main()
