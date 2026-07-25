from __future__ import annotations

import sqlite3
import unittest

from app.decision.helpers import fetch_one, safe_float


class DecisionHelpersTests(unittest.TestCase):
    def test_safe_float_converts_supported_values(self):
        self.assertEqual(safe_float(12), 12.0)
        self.assertEqual(safe_float(12.5), 12.5)
        self.assertEqual(safe_float("21.75"), 21.75)

    def test_safe_float_uses_default_for_missing_or_invalid_values(self):
        self.assertEqual(safe_float(None), 0.0)
        self.assertEqual(safe_float(""), 0.0)
        self.assertEqual(safe_float("abc", default=7.5), 7.5)
        self.assertEqual(safe_float(object(), default=3.0), 3.0)

    def test_fetch_one_returns_matching_row(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        try:
            connection.execute(
                "CREATE TABLE sample(id INTEGER PRIMARY KEY, name TEXT)"
            )
            connection.execute(
                "INSERT INTO sample(name) VALUES(?)",
                ("ABC",),
            )

            row = fetch_one(
                connection,
                "SELECT id, name FROM sample WHERE name=?",
                ("ABC",),
            )

            self.assertIsNotNone(row)
            self.assertEqual(row["name"], "ABC")
        finally:
            connection.close()

    def test_fetch_one_returns_none_when_no_row_matches(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute(
                "CREATE TABLE sample(id INTEGER PRIMARY KEY, name TEXT)"
            )

            row = fetch_one(
                connection,
                "SELECT id, name FROM sample WHERE name=?",
                ("BRAK",),
            )

            self.assertIsNone(row)
        finally:
            connection.close()

    def test_fetch_one_returns_none_for_operational_error(self):
        connection = sqlite3.connect(":memory:")
        try:
            row = fetch_one(
                connection,
                "SELECT value FROM missing_table",
            )

            self.assertIsNone(row)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
