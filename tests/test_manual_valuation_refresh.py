from __future__ import annotations

import json
import sqlite3
import unittest
from unittest.mock import patch

from app.database.db import init_schema
from app.market.quotes import refresh_all


class ManualValuationRefreshTests(unittest.TestCase):

    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        init_schema(self.connection)

        self.connection.execute(
            """
            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                enabled,
                fair_value,
                fair_value_source
            )
            VALUES(
                'ABC',
                'ABC SA',
                'GPW',
                'PLN',
                1,
                100.0,
                'MANUAL'
            )
            """
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_refresh_all_creates_snapshot_for_updated_manual_valuation(self):
        prices = {
            "ABC.WA": 80.0,
            "PLN=X": 3.95,
            "EURPLN=X": 4.28,
        }

        with patch(
            "app.market.quotes.latest_price",
            side_effect=lambda symbol: prices.get(symbol),
        ):
            result = refresh_all(self.connection)

        self.assertEqual(result["updated"], 1)
        self.assertEqual(result["manual_snapshots"], 1)
        self.assertNotIn("ABC → ABC.WA", result["failed"])

        row = self.connection.execute(
            """
            SELECT
                current_price,
                fair_value,
                margin_of_safety_pct,
                upside_pct,
                confidence,
                rating,
                valuation_json
            FROM valuation_snapshots
            WHERE ticker = 'ABC'
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

        self.assertIsNotNone(row)
        self.assertAlmostEqual(row["current_price"], 80.0)
        self.assertAlmostEqual(row["fair_value"], 100.0)
        self.assertAlmostEqual(row["margin_of_safety_pct"], 20.0)
        self.assertAlmostEqual(row["upside_pct"], 25.0)
        self.assertEqual(row["confidence"], 70)
        self.assertEqual(row["rating"], "ATRAKCYJNA WYCENA")

        payload = json.loads(row["valuation_json"])
        self.assertEqual(payload["source"], "MANUAL")

    def test_failed_quote_does_not_create_snapshot_from_old_price(self):
        self.connection.execute(
            """
            INSERT INTO quotes(
                ticker,
                provider_ticker,
                quote_time,
                price,
                currency,
                source
            )
            VALUES(
                'ABC',
                'ABC.WA',
                '2026-07-29T12:00:00',
                75.0,
                'PLN',
                'OLD'
            )
            """
        )
        self.connection.commit()

        prices = {
            "PLN=X": 3.95,
            "EURPLN=X": 4.28,
        }

        with patch(
            "app.market.quotes.latest_price",
            side_effect=lambda symbol: prices.get(symbol),
        ):
            result = refresh_all(self.connection)

        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["manual_snapshots"], 0)
        self.assertIn(
            "ABC → ABC.WA",
            result["failed"],
        )

        count = self.connection.execute(
            """
            SELECT COUNT(*)
            FROM valuation_snapshots
            WHERE ticker = 'ABC'
            """
        ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_automatic_fair_value_is_not_snapshotted_as_manual(self):
        self.connection.execute(
            """
            UPDATE watchlist
            SET fair_value_source = 'VALUATION_ENGINE'
            WHERE ticker = 'ABC'
            """
        )
        self.connection.commit()

        prices = {
            "ABC.WA": 80.0,
            "PLN=X": 3.95,
            "EURPLN=X": 4.28,
        }

        with patch(
            "app.market.quotes.latest_price",
            side_effect=lambda symbol: prices.get(symbol),
        ):
            result = refresh_all(self.connection)

        self.assertEqual(result["updated"], 1)
        self.assertEqual(result["manual_snapshots"], 0)

        count = self.connection.execute(
            """
            SELECT COUNT(*)
            FROM valuation_snapshots
            WHERE ticker = 'ABC'
            """
        ).fetchone()[0]

        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
