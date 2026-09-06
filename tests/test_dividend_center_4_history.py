import sqlite3
import unittest
from app.services.dividend_history import build_dividend_market_history


class DividendCenter4HistoryTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("""CREATE TABLE dividend_history_external(
            ticker TEXT, company_name TEXT, ex_date TEXT, payment_date TEXT,
            amount_per_share REAL, currency TEXT, source TEXT, updated_at TEXT)""")
        self.conn.executemany(
            "INSERT INTO dividend_history_external VALUES(?,?,?,?,?,?,?,?)",
            [
                ("EAH", "Esotiq Henderson", "2025-09-26", "", 3.0, "PLN", "YFINANCE", "2026-09-01"),
                ("PZU", "PZU", "2025-09-24", "", 4.47, "PLN", "YFINANCE", "2026-09-01"),
                ("PZU", "PZU", "2024-09-16", "", 4.34, "PLN", "YFINANCE", "2026-09-01"),
            ],
        )

    def tearDown(self):
        self.conn.close()

    def test_history_keeps_source_and_semantics(self):
        result = build_dividend_market_history(self.conn)
        self.assertEqual(result["scope"], "market-reference-history")
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["company_count"], 2)
        self.assertEqual(result["sources"], ["YFINANCE"])
        self.assertIn("XTB", result["semantics"]["actual_payments"])

    def test_company_summary_uses_latest_market_record(self):
        result = build_dividend_market_history(self.conn)
        pzu = next(x for x in result["companies"] if x["ticker"] == "PZU")
        self.assertEqual(pzu["history_count"], 2)
        self.assertEqual(pzu["latest_ex_date"], "2025-09-24")
        self.assertEqual(pzu["latest_amount_per_share"], 4.47)
        self.assertEqual(pzu["first_ex_date"], "2024-09-16")
