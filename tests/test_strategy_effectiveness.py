from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.strategy_effectiveness import (
    create_manual_error,
    list_manual_errors,
    strategy_report,
)


class StrategyEffectivenessTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        self.conn.execute(
            """
            INSERT INTO instruments(ticker,ticker_full,name,market,currency)
            VALUES('ABC','ABC.PL','ABC SA','GPW','PLN')
            """
        )
        self.conn.execute(
            """
            INSERT INTO quotes(
                ticker,provider_ticker,quote_time,price,currency,source
            ) VALUES('ABC','ABC.WA','2026-01-10',24,'PLN','TEST')
            """
        )
        self.conn.execute(
            """
            INSERT INTO investor_decisions(
                created_at,updated_at,ticker,company_name,action,status,
                planned_shares,planned_price,target_price,stop_price,
                execution_price,execution_shares,engine_score,confidence,
                reason,note,closing_note
            ) VALUES(
                '2026-01-01T10:00:00','2026-01-01T10:00:00',
                'ABC','ABC SA','KUP','WYKONANA',
                10,20,30,16,20,10,85,90,
                'KUP 1 — test','',''
            )
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_strategy_report(self):
        report = strategy_report(self.conn)
        self.assertEqual(report["decision_count"], 1)
        self.assertGreater(report["current"]["average"], 0)
        self.assertEqual(report["score_buckets"][0]["group"], "80+")

    def test_manual_error(self):
        error_id = create_manual_error(
            self.conn,
            decision_id=None,
            ticker="ABC",
            error_type="Za duża pozycja",
            severity=4,
            description="Test",
            corrective_rule="Limit 12%",
        )
        self.assertGreater(error_id, 0)
        rows = list_manual_errors(self.conn)
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
