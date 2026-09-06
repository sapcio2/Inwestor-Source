from __future__ import annotations

import sqlite3
import unittest

from app.services.report_center import (
    _financial_statement_comparison,
    _pct_change,
    _quarter_end_offset,
)


class ReportCenterRC12Tests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.execute(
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

    def add(self, ident, period_end, revenue, ebitda, ebit, net_income, eps, fcf, *, period_type="QUARTERLY"):
        self.c.execute(
            """
            INSERT INTO financial_statements
            (id,market,ticker,period_end,period_type,fiscal_year,fiscal_quarter,currency,revenue,ebitda,ebit,net_income,eps,free_cash_flow,source,reported_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (ident,"GPW","ABC",period_end,period_type,int(period_end[:4]),None,"PLN",revenue,ebitda,ebit,net_income,eps,fcf,"TEST",period_end),
        )

    def test_pct_change(self):
        self.assertAlmostEqual(_pct_change(120, 100), 20.0)
        self.assertAlmostEqual(_pct_change(80, 100), -20.0)
        self.assertIsNone(_pct_change(10, 0))
        self.assertIsNone(_pct_change(None, 10))

    def test_quarter_offsets(self):
        self.assertEqual(_quarter_end_offset("2026-06-30", -1), "2026-03-31")
        self.assertEqual(_quarter_end_offset("2026-06-30", -4), "2025-06-30")
        self.assertEqual(_quarter_end_offset("2026-03-31", -1), "2025-12-31")

    def test_quarterly_yoy_qoq_and_margins(self):
        self.add(1, "2025-06-30", 80, 16, 12, 8, 0.8, 4)
        self.add(2, "2026-03-31", 90, 18, 13.5, 9, 0.9, 5)
        self.add(3, "2026-06-30", 100, 25, 20, 10, 1.0, 6)
        statement = dict(self.c.execute("SELECT * FROM financial_statements WHERE id=3").fetchone())
        result = _financial_statement_comparison(self.c, statement=statement)
        self.assertEqual(result["previous_period_end"], "2026-03-31")
        self.assertEqual(result["yoy_period_end"], "2025-06-30")
        self.assertAlmostEqual(result["metrics"]["revenue"]["qoq_pct"], (100 - 90) / 90 * 100)
        self.assertAlmostEqual(result["metrics"]["revenue"]["yoy_pct"], 25.0)
        self.assertAlmostEqual(result["margins"]["ebitda_pct"], 25.0)
        self.assertAlmostEqual(result["margins"]["ebit_pct"], 20.0)
        self.assertAlmostEqual(result["margins"]["net_income_pct"], 10.0)

    def test_missing_comparison_periods_are_none(self):
        self.add(1, "2026-06-30", 100, 20, 15, 10, 1, 5)
        statement = dict(self.c.execute("SELECT * FROM financial_statements WHERE id=1").fetchone())
        result = _financial_statement_comparison(self.c, statement=statement)
        self.assertIsNone(result["previous_period_end"])
        self.assertIsNone(result["yoy_period_end"])
        self.assertIsNone(result["metrics"]["revenue"]["qoq_pct"])
        self.assertIsNone(result["metrics"]["revenue"]["yoy_pct"])

    def test_annual_has_yoy_but_no_qoq(self):
        self.add(1, "2025-12-31", 100, 20, 15, 10, 1, 5, period_type="ANNUAL")
        self.add(2, "2026-12-31", 120, 24, 18, 12, 1.2, 6, period_type="ANNUAL")
        statement = dict(self.c.execute("SELECT * FROM financial_statements WHERE id=2").fetchone())
        result = _financial_statement_comparison(self.c, statement=statement)
        self.assertIsNone(result["previous_period_end"])
        self.assertEqual(result["yoy_period_end"], "2025-12-31")
        self.assertIsNone(result["metrics"]["revenue"]["qoq_pct"])
        self.assertAlmostEqual(result["metrics"]["revenue"]["yoy_pct"], 20.0)

    def test_negative_previous_value_uses_absolute_denominator(self):
        self.assertAlmostEqual(_pct_change(5, -10), 150.0)


if __name__ == "__main__":
    unittest.main()
