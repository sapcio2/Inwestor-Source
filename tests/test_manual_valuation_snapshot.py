from __future__ import annotations

import json
import sqlite3
import unittest

from app.core.services.manual_valuation_snapshot import (
    save_manual_valuation_snapshot,
)
from app.database.db import init_schema


class ManualValuationSnapshotTests(unittest.TestCase):

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        self.conn.execute(
            """
            INSERT INTO quotes(
                ticker,provider_ticker,quote_time,price,currency,source
            )
            VALUES(
                'ABC','ABC.WA','2026-07-30T12:00:00',
                80.0,'PLN','TEST'
            )
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_saves_manual_snapshot(self):
        snapshot_id = save_manual_valuation_snapshot(
            self.conn,
            ticker="abc",
            name="ABC SA",
            currency="PLN",
            fair_value=100.0,
        )
        self.conn.commit()

        self.assertIsNotNone(snapshot_id)

        row = self.conn.execute(
            "SELECT * FROM valuation_snapshots WHERE id = ?",
            (snapshot_id,),
        ).fetchone()

        self.assertEqual(row["ticker"], "ABC")
        self.assertAlmostEqual(row["fair_value"], 100.0)
        self.assertAlmostEqual(row["margin_of_safety_pct"], 20.0)
        self.assertAlmostEqual(row["upside_pct"], 25.0)
        self.assertEqual(row["confidence"], 70)
        self.assertEqual(row["rating"], "ATRAKCYJNA WYCENA")

        payload = json.loads(row["valuation_json"])
        self.assertEqual(payload["source"], "MANUAL")

    def test_missing_quote_does_not_create_snapshot(self):
        snapshot_id = save_manual_valuation_snapshot(
            self.conn,
            ticker="XYZ",
            name="XYZ SA",
            currency="PLN",
            fair_value=100.0,
        )

        self.assertIsNone(snapshot_id)

        count = self.conn.execute(
            """
            SELECT COUNT(*)
            FROM valuation_snapshots
            WHERE ticker = 'XYZ'
            """
        ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_missing_fair_value_does_not_create_snapshot(self):
        snapshot_id = save_manual_valuation_snapshot(
            self.conn,
            ticker="ABC",
            name="ABC SA",
            currency="PLN",
            fair_value=None,
        )

        self.assertIsNone(snapshot_id)

    def test_negative_margin_gets_expensive_rating(self):
        snapshot_id = save_manual_valuation_snapshot(
            self.conn,
            ticker="ABC",
            name="ABC SA",
            currency="PLN",
            fair_value=60.0,
        )
        self.conn.commit()

        row = self.conn.execute(
            """
            SELECT margin_of_safety_pct, rating
            FROM valuation_snapshots
            WHERE id = ?
            """,
            (snapshot_id,),
        ).fetchone()

        self.assertLess(row["margin_of_safety_pct"], -15.0)
        self.assertEqual(
            row["rating"],
            "DROGO WZGLĘDEM MODELU",
        )


if __name__ == "__main__":
    unittest.main()
