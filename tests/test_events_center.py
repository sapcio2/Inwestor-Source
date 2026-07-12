from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.services.events_center import (
    broker_dividend_register,
    event_center,
    event_summary,
    upsert_event,
)


class EventsCenterTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_event_upsert(self):
        event_id = upsert_event(
            self.conn,
            ticker="ABC",
            company_name="ABC SA",
            event_type="RAPORT KWARTALNY",
            event_date="2099-01-01",
            source="TEST",
        )
        self.assertGreaterEqual(event_id, 0)
        rows = event_center(self.conn, 0, 30000)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ticker"], "ABC")

    def test_broker_dividend_register(self):
        self.conn.execute(
            """
            INSERT INTO cash_operations(
                xtb_id,operation_time,operation_type,ticker,instrument,
                amount,currency,account_number,account_type,comment,source_file
            ) VALUES(
                'd1','2026-01-01T10:00:00','Dividend','ABC','ABC SA',
                100,'PLN','1','ZWYKŁY','ABC.PL PLN 2.0000/ SHR','test.csv'
            )
            """
        )
        self.conn.execute(
            """
            INSERT INTO cash_operations(
                xtb_id,operation_time,operation_type,ticker,instrument,
                amount,currency,account_number,account_type,comment,source_file
            ) VALUES(
                't1','2026-01-01T10:00:01','Withholding tax','ABC','ABC SA',
                -19,'PLN','1','ZWYKŁY','ABC.PL PLN WHT 19%','test.csv'
            )
            """
        )
        self.conn.commit()
        rows = broker_dividend_register(self.conn)
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["net"], 81.0)
        self.assertAlmostEqual(rows[0]["shares_estimated"], 50.0)


if __name__ == "__main__":
    unittest.main()
