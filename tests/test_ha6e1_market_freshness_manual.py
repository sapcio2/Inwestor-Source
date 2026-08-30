from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch

from app.backend.market_data import refresh_market_data


class HA6e1MarketFreshnessManualTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row

    def tearDown(self) -> None:
        self.connection.close()

    def test_manual_gpw_refresh_persists_canonical_freshness(self) -> None:
        fake_result = {"targets": 150, "updated": 150, "failed": [], "manual_snapshots": 3}
        with patch("app.backend.market_data.refresh_all", return_value=fake_result):
            result = refresh_market_data(self.connection, scope="GPW")

        self.assertEqual("SUCCESS", result["status"])
        row = self.connection.execute(
            "SELECT scope,status,targets,updated,failed_count FROM market_refresh_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(("GPW", "SUCCESS", 150, 150, 0), tuple(row))

    def test_partial_refresh_is_persisted_as_partial(self) -> None:
        fake_result = {"targets": 518, "updated": 516, "failed": ["AAA", "BBB"], "manual_snapshots": 0}
        with patch("app.backend.market_data.refresh_all", return_value=fake_result):
            result = refresh_market_data(self.connection, scope="USA")

        self.assertEqual("PARTIAL", result["status"])
        row = self.connection.execute(
            "SELECT scope,status,targets,updated,failed_count FROM market_refresh_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(("USA", "PARTIAL", 518, 516, 2), tuple(row))


if __name__ == "__main__":
    unittest.main()
