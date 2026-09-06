from __future__ import annotations

import sqlite3
import unittest

from app.services.report_center import _financial_statement_summary


class ReportCenterRC11bFix3Tests(unittest.TestCase):
    def connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        connection.execute(
            """
            CREATE TABLE financial_statements (
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                period_end TEXT,
                period_type TEXT,
                fiscal_year INTEGER,
                fiscal_quarter INTEGER,
                currency TEXT,
                revenue REAL,
                ebitda REAL,
                ebit REAL,
                net_income REAL,
                eps REAL,
                operating_cash_flow REAL,
                free_cash_flow REAL,
                source TEXT,
                reported_at TEXT
            )
            """
        )
        return connection

    def insert_statement(self, connection, *, row_id, period_end, revenue):
        connection.execute(
            """
            INSERT INTO financial_statements (
                id, market, ticker, period_end, period_type,
                fiscal_year, fiscal_quarter, currency,
                revenue, ebitda, ebit, net_income, eps,
                operating_cash_flow, free_cash_flow,
                source, reported_at
            )
            VALUES (?, 'GPW', 'DNP', ?, 'QUARTERLY',
                    2026, NULL, 'PLN',
                    ?, NULL, NULL, NULL, NULL,
                    NULL, NULL, 'YAHOO_FINANCE', ?)
            """,
            (row_id, period_end, revenue, period_end),
        )

    def test_may_event_uses_march_quarter(self):
        c = self.connection()
        self.insert_statement(c, row_id=1, period_end="2026-03-31", revenue=100)
        result = _financial_statement_summary(
            c, ticker="DNP", event_date="2026-05-14"
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["period_end"], "2026-03-31")
        self.assertEqual(result["revenue"], 100)

    def test_august_event_does_not_fall_back_to_march(self):
        c = self.connection()
        self.insert_statement(c, row_id=1, period_end="2026-03-31", revenue=100)
        result = _financial_statement_summary(
            c, ticker="DNP", event_date="2026-08-20"
        )
        self.assertIsNone(result)

    def test_august_event_uses_june_quarter_when_available(self):
        c = self.connection()
        self.insert_statement(c, row_id=1, period_end="2026-03-31", revenue=100)
        self.insert_statement(c, row_id=2, period_end="2026-06-30", revenue=200)
        result = _financial_statement_summary(
            c, ticker="DNP", event_date="2026-08-20"
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["period_end"], "2026-06-30")
        self.assertEqual(result["revenue"], 200)

    def test_february_event_maps_to_previous_december(self):
        c = self.connection()
        c.execute(
            """
            INSERT INTO financial_statements (
                id, market, ticker, period_end, period_type,
                fiscal_year, fiscal_quarter, currency,
                revenue, source, reported_at
            )
            VALUES (
                3, 'USA', 'MSFT', '2025-12-31', 'QUARTERLY',
                2025, 4, 'USD', 300, 'YAHOO_FINANCE', '2025-12-31'
            )
            """
        )
        result = _financial_statement_summary(
            c, ticker="MSFT", event_date="2026-02-01"
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["period_end"], "2025-12-31")

    def test_invalid_event_date_returns_none(self):
        c = self.connection()
        result = _financial_statement_summary(c, ticker="DNP", event_date="")
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
