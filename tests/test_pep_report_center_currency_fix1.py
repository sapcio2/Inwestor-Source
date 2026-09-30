import inspect
import sqlite3
import unittest
from unittest.mock import patch

import app.services.report_center as rc


class PepReportCenterCurrencyFix1Tests(unittest.TestCase):
    def test_build_path_prefers_official_gpw_statement(self):
        source = inspect.getsource(rc.build_report_center)
        self.assertIn("PEP_CURRENCY_FIX1", source)
        self.assertIn('strip().upper() == "GPW"', source)
        self.assertIn("official_statement = _gpw_official_statement_from_overrides", source)
        self.assertIn('item["financial_statement"] = official_statement', source)

    def test_official_statement_keeps_pln_and_no_foreign_fill(self):
        con = sqlite3.connect(":memory:")
        con.row_factory = sqlite3.Row
        con.execute("""
            CREATE TABLE report_metric_overrides (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL, event_date TEXT NOT NULL,
                period_end TEXT NOT NULL, metric TEXT NOT NULL,
                value REAL NOT NULL, currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'OFFICIAL_REPORT',
                source_url TEXT NOT NULL DEFAULT '',
                source_published_at TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', verified_at TEXT NOT NULL DEFAULT '',
                UNIQUE(ticker,event_date,period_end,metric)
            )
        """)
        con.executemany("""
            INSERT INTO report_metric_overrides
            (ticker,event_date,period_end,metric,value,currency,source,source_published_at)
            VALUES (?,?,?,?,?,?,'OFFICIAL_REPORT','2026-09-30T17:15:00')
        """, [
            ("PEP","2026-09-30","2026-06-30","revenue",1752468.0,"PLN"),
            ("PEP","2026-09-30","2026-06-30","ebit",108886.0,"PLN"),
            ("PEP","2026-09-30","2026-06-30","net_income",43160.0,"PLN"),
        ])
        with patch.object(rc, "_official_report_period_type", return_value="QUARTERLY"), patch.object(
            rc, "_financial_statement_comparison",
            return_value={"previous_period_end":None,"yoy_period_end":None,"metrics":{},"margins":{}},
        ):
            st = rc._gpw_official_statement_from_overrides(
                con, ticker="PEP", event_date="2026-09-30"
            )
        self.assertIsNotNone(st)
        self.assertEqual(st["market"], "GPW")
        self.assertEqual(st["ticker"], "PEP")
        self.assertEqual(st["currency"], "PLN")
        self.assertEqual(st["revenue"], 1752468.0)
        self.assertIsNone(st["ebitda"])
        self.assertIsNone(st["free_cash_flow"])
        self.assertEqual(st["source"], "OFFICIAL_REPORT")


if __name__ == "__main__":
    unittest.main()
