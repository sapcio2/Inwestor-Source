from __future__ import annotations

import unittest
from datetime import datetime

from app.ui.valuation_tab import _history_chart_points


class ValuationHistoryChartTests(unittest.TestCase):
    def test_points_are_sorted_oldest_first(self):
        rows = [
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": 30.0,
            },
            {
                "created_at": "2026-07-28T10:00:00",
                "fair_value": 20.0,
            },
            {
                "created_at": "2026-07-29T10:00:00",
                "fair_value": 25.0,
            },
        ]

        points = _history_chart_points(rows)

        self.assertEqual(
            points,
            [
                (datetime(2026, 7, 28, 10, 0), 20.0),
                (datetime(2026, 7, 29, 10, 0), 25.0),
                (datetime(2026, 7, 30, 10, 0), 30.0),
            ],
        )

    def test_invalid_rows_are_ignored(self):
        rows = [
            {
                "created_at": "niepoprawna-data",
                "fair_value": 30.0,
            },
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": 0.0,
            },
            {
                "created_at": "2026-07-30T11:00:00",
                "fair_value": "abc",
            },
        ]

        self.assertEqual(
            _history_chart_points(rows),
            [],
        )

    def test_accepts_sqlite_row_compatible_dicts(self):
        rows = [
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": "42.50",
                "source": "MANUAL",
            },
        ]

        points = _history_chart_points(rows)

        self.assertEqual(
            points,
            [(datetime(2026, 7, 30, 10, 0), 42.5)],
        )


if __name__ == "__main__":
    unittest.main()
