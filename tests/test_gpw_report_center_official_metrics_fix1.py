import sqlite3
import unittest

from app.services.report_center import _gpw_official_statement_from_overrides


class GpwReportCenterOfficialMetricsFix1Tests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE financial_statements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                period_end TEXT NOT NULL,
                period_type TEXT NOT NULL,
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
        """)
        self.db.execute("""
            CREATE TABLE report_metric_overrides (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                event_date TEXT NOT NULL,
                period_end TEXT NOT NULL,
                metric TEXT NOT NULL,
                value REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT '',
                source_url TEXT NOT NULL DEFAULT '',
                source_published_at TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                verified_at TEXT NOT NULL,
                UNIQUE(ticker,event_date,period_end,metric)
            )
        """)

        # Poprzedni kwartał oraz okres r/r.
        for period, revenue, ebitda, ebit, net_income in (
            ("2026-03-31", 140.0, 30.0, 20.0, 15.0),
            ("2025-06-30", 100.0, 20.0, 10.0, 8.0),
        ):
            self.db.execute("""
                INSERT INTO financial_statements(
                    market,ticker,period_end,period_type,fiscal_year,fiscal_quarter,
                    currency,revenue,ebitda,ebit,net_income,source,reported_at
                )
                VALUES('GPW','TST',?,'QUARTERLY',2026,2,'PLN',?,?,?,?,
                       'YAHOO_FINANCE',?)
            """, (period, revenue, ebitda, ebit, net_income, period))

        for metric, value, source in (
            ("revenue", 150.0, "BANKIER_NOTORIA_QUARTERLY"),
            ("ebitda", 40.0, "BANKIER_PAP_RESULT_ARTICLE"),
            ("ebit", 25.0, "BANKIER_NOTORIA_QUARTERLY"),
            ("net_income", 20.0, "BANKIER_NOTORIA_QUARTERLY"),
        ):
            self.db.execute("""
                INSERT INTO report_metric_overrides(
                    ticker,event_date,period_end,metric,value,currency,source,
                    source_url,source_published_at,notes,verified_at
                )
                VALUES(
                    'TST','2026-09-15','2026-06-30',?,?,'PLN',?,
                    'https://example.invalid/source','2026-09-15T19:00:00',
                    'test','2026-09-16T17:40:37+00:00'
                )
            """, (metric, value, source))
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_builds_current_statement_from_official_metrics(self):
        result = _gpw_official_statement_from_overrides(
            self.db, ticker="TST", event_date="2026-09-15"
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["period_end"], "2026-06-30")
        self.assertEqual(result["period_type"], "QUARTERLY")
        self.assertEqual(result["revenue"], 150.0)
        self.assertEqual(result["ebitda"], 40.0)
        self.assertEqual(result["ebit"], 25.0)
        self.assertEqual(result["net_income"], 20.0)
        self.assertTrue(result["official_report_metrics"])
        self.assertIn("comparison", result)
        self.assertIn("assessment", result)

    def test_keeps_financial_statements_read_only(self):
        before = self.db.execute(
            "SELECT COUNT(*) FROM financial_statements"
        ).fetchone()[0]
        _gpw_official_statement_from_overrides(
            self.db, ticker="TST", event_date="2026-09-15"
        )
        after = self.db.execute(
            "SELECT COUNT(*) FROM financial_statements"
        ).fetchone()[0]
        self.assertEqual(before, after)

    def test_returns_none_without_official_metrics(self):
        result = _gpw_official_statement_from_overrides(
            self.db, ticker="NONE", event_date="2026-09-15"
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
