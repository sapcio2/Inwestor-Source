from __future__ import annotations

from pathlib import Path
import sqlite3
import unittest

from app.backend.financial_statements import import_financial_statements_coverage


class _Provider:
    name = "TEST"

    def __init__(self):
        self.calls = []

    def fetch(self, target, *, known_periods):
        self.calls.append(target.ticker)
        return [
            {"period_end": "2025-12-31", "period_type": "ANNUAL", "source": "TEST"},
            {"period_end": "2024-12-31", "period_type": "ANNUAL", "source": "TEST"},
        ]


class FinancialCoverageAutomationCompatibilityFix1Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE market_intelligence_universe(
              market TEXT, ticker TEXT, name TEXT, provider_ticker TEXT,
              currency TEXT, enabled INTEGER DEFAULT 1, favorite INTEGER DEFAULT 0
            );
            CREATE TABLE financial_statements(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              market TEXT NOT NULL, ticker TEXT NOT NULL, period_end TEXT NOT NULL,
              period_type TEXT NOT NULL, fiscal_year INTEGER, fiscal_quarter INTEGER,
              currency TEXT, revenue REAL, ebitda REAL, ebit REAL, net_income REAL,
              eps REAL, operating_cash_flow REAL, free_cash_flow REAL,
              total_assets REAL, total_liabilities REAL, equity REAL,
              current_assets REAL, current_liabilities REAL, total_debt REAL,
              cash_and_cash_equivalents REAL, pretax_income REAL, tax_expense REAL,
              accounts_receivable REAL, gross_profit REAL, property_plant_equipment REAL,
              depreciation REAL, sga_expense REAL,
              income_from_continuing_operations REAL,
              retained_earnings REAL, weighted_average_shares_diluted REAL,
              source TEXT, reported_at TEXT,
              created_at TEXT, updated_at TEXT,
              UNIQUE(market, ticker, period_end, period_type)
            );
            CREATE TABLE financial_statement_sync_history(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              market TEXT, ticker TEXT, provider TEXT, status TEXT,
              fetched_count INTEGER, saved_count INTEGER, skipped_count INTEGER,
              error TEXT, started_at TEXT, finished_at TEXT
            );
            """
        )
        for ticker in ("IBM", "NVDA", "MSFT"):
            self.conn.execute(
                "INSERT INTO market_intelligence_universe VALUES('USA',?,?,?,?,1,0)",
                (ticker, ticker, ticker, "USD"),
            )
        for year in (2024, 2025):
            self.conn.execute(
                """INSERT INTO financial_statements(
                     market,ticker,period_end,period_type,source
                   ) VALUES('USA','IBM',?,'ANNUAL','TEST')""",
                (f"{year}-12-31",),
            )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_rc180k_already_covered_contract_is_preserved(self):
        provider = _Provider()
        result = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=10,
            min_annual_reports=2, skip_recent_hours=24,
        )
        self.assertEqual(result["already_covered"], 1)
        self.assertNotIn("IBM", provider.calls)
        self.assertEqual(result["covered_targets"], 3)

    def test_rc180k_frontend_markers_are_preserved_without_restoring_cap(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn("Uzupełnij coverage", html)
        self.assertIn("maxBatches = 4", app)
        self.assertNotIn("const maxBatches = 4", app)
        self.assertIn("continues until the selected market pass is complete", app)


if __name__ == "__main__":
    unittest.main()
