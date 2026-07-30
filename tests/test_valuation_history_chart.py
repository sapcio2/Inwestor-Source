from __future__ import annotations

import unittest
from datetime import datetime

from app.ui.valuation_tab import (
    _history_chart_points,
    _history_chart_series,
    _history_chart_snapshot_rows,
    _history_snapshot_details,
)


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


class ValuationHistoryChartSeriesTests(unittest.TestCase):
    def test_builds_fair_value_and_market_price_series(self):
        rows = [
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": "42.50",
                "current_price": "38.25",
            },
        ]

        self.assertEqual(
            _history_chart_series(rows),
            [(datetime(2026, 7, 30, 10, 0), 42.5, 38.25)],
        )

    def test_partial_series_keeps_available_value(self):
        rows = [
            {
                "created_at": "2026-07-29T10:00:00",
                "fair_value": 40.0,
                "current_price": None,
            },
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": None,
                "current_price": 39.0,
            },
        ]

        self.assertEqual(
            _history_chart_series(rows),
            [
                (datetime(2026, 7, 29, 10, 0), 40.0, None),
                (datetime(2026, 7, 30, 10, 0), None, 39.0),
            ],
        )

    def test_series_are_sorted_oldest_first(self):
        rows = [
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": 42.0,
                "current_price": 40.0,
            },
            {
                "created_at": "2026-07-28T10:00:00",
                "fair_value": 38.0,
                "current_price": 36.0,
            },
        ]

        result = _history_chart_series(rows)

        self.assertEqual(result[0][0], datetime(2026, 7, 28, 10, 0))
        self.assertEqual(result[1][0], datetime(2026, 7, 30, 10, 0))

    def test_rows_without_any_positive_value_are_ignored(self):
        rows = [
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": 0,
                "current_price": -1,
            },
            {
                "created_at": "niepoprawna-data",
                "fair_value": 42,
                "current_price": 40,
            },
        ]

        self.assertEqual(_history_chart_series(rows), [])


class ValuationHistorySnapshotDetailsTests(unittest.TestCase):
    def test_snapshot_rows_keep_metadata_and_sort_by_date(self):
        rows = [
            {
                "created_at": "2026-07-30T10:00:00",
                "fair_value": 42.0,
                "current_price": 40.0,
                "source": "MANUAL",
            },
            {
                "created_at": "2026-07-28T10:00:00",
                "fair_value": 38.0,
                "current_price": 36.0,
                "source": "VALUATION_ENGINE",
            },
        ]

        snapshots = _history_chart_snapshot_rows(rows)

        self.assertEqual(
            snapshots[0]["_chart_timestamp"],
            datetime(2026, 7, 28, 10, 0),
        )
        self.assertEqual(snapshots[1]["source"], "MANUAL")

    def test_details_include_core_snapshot_fields(self):
        details = _history_snapshot_details(
            {
                "created_at": "2026-07-30T10:15:00",
                "fair_value": 42.5,
                "current_price": 38.25,
                "margin_of_safety_pct": 11.11,
                "confidence": 87,
                "source": "MANUAL",
            }
        )

        self.assertIn("2026-07-30 10:15", details)
        self.assertIn("Fair Value: 42.50", details)
        self.assertIn("Market Price: 38.25", details)
        self.assertIn("Margin of Safety: 11.11%", details)
        self.assertIn("Źródło: MANUAL", details)
        self.assertIn("Pewność: 87%", details)

    def test_details_use_safe_fallbacks(self):
        details = _history_snapshot_details(
            {
                "created_at": "",
                "fair_value": None,
                "current_price": "abc",
                "margin_of_safety_pct": None,
                "confidence": None,
                "source": "",
            }
        )

        self.assertIn("Data: —", details)
        self.assertIn("Fair Value: —", details)
        self.assertIn("Market Price: —", details)
        self.assertIn("Źródło: VALUATION_ENGINE", details)


if __name__ == "__main__":
    unittest.main()
