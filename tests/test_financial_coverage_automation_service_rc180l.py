from __future__ import annotations

import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from app.backend.financial_statements import import_financial_statements_coverage


class _Provider:
    name = "TEST"

    def __init__(self):
        self.calls: list[str] = []

    def fetch(self, target, *, known_periods):
        self.calls.append(target.ticker)
        return [
            {
                "period_end": "2025-12-31",
                "period_type": "ANNUAL",
                "fiscal_year": 2025,
                "currency": target.currency or "USD",
                "revenue": 100.0,
                "net_income": 10.0,
                "source": self.name,
            },
            {
                "period_end": "2024-12-31",
                "period_type": "ANNUAL",
                "fiscal_year": 2024,
                "currency": target.currency or "USD",
                "revenue": 90.0,
                "net_income": 9.0,
                "source": self.name,
            },
        ]


class _FailingProvider(_Provider):
    def fetch(self, target, *, known_periods):
        self.calls.append(target.ticker)
        raise RuntimeError("provider unavailable")


class FinancialCoverageAutomationServiceTests(unittest.TestCase):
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

    def tearDown(self):
        self.conn.close()

    def _add(self, ticker: str):
        self.conn.execute(
            "INSERT INTO market_intelligence_universe VALUES('USA', ?, ?, ?, 'USD', 1, 0)",
            (ticker, ticker, ticker),
        )
        self.conn.commit()

    def test_batch_reports_true_coverage_counter(self):
        for ticker in ("AAA", "BBB", "CCC"):
            self._add(ticker)
        provider = _Provider()
        result = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=2,
            min_annual_reports=2, skip_recent_hours=24,
        )
        self.assertEqual(result["eligible_targets"], 3)
        self.assertEqual(result["covered_targets"], 2)
        self.assertEqual(result["coverage_pct"], 66.7)
        self.assertEqual(result["processed"], 2)
        self.assertEqual(result["remaining"], 1)

    def test_recent_success_is_skipped_even_when_coverage_is_missing(self):
        self._add("AAA")
        recent = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(timespec="seconds")
        self.conn.execute(
            """INSERT INTO financial_statement_sync_history(
                 market,ticker,provider,status,fetched_count,saved_count,skipped_count,
                 error,started_at,finished_at
               ) VALUES('USA','AAA','TEST','OK',0,0,0,'',?,?)""",
            (recent, recent),
        )
        self.conn.commit()
        provider = _Provider()
        result = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=25,
            min_annual_reports=2, skip_recent_hours=24,
        )
        self.assertEqual(provider.calls, [])
        self.assertEqual(result["recently_checked"], 1)
        self.assertEqual(result["processed"], 0)
        self.assertEqual(result["remaining"], 0)

    def test_recent_provider_error_is_deferred_on_next_batch(self):
        self._add("AAA")
        provider = _FailingProvider()
        first = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=25,
            min_annual_reports=2, skip_recent_hours=24,
        )
        self.assertEqual(first["failed"], 1)
        self.assertEqual(first["retry_deferred"], 1)

        second = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=25,
            min_annual_reports=2, skip_recent_hours=24,
        )
        self.assertEqual(provider.calls, ["AAA"])
        self.assertEqual(second["processed"], 0)
        self.assertEqual(second["retry_deferred"], 1)

    def test_old_success_is_processed_again(self):
        self._add("AAA")
        old = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat(timespec="seconds")
        self.conn.execute(
            """INSERT INTO financial_statement_sync_history(
                 market,ticker,provider,status,fetched_count,saved_count,skipped_count,
                 error,started_at,finished_at
               ) VALUES('USA','AAA','TEST','OK',0,0,0,'',?,?)""",
            (old, old),
        )
        self.conn.commit()
        provider = _Provider()
        result = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=25,
            min_annual_reports=2, skip_recent_hours=24,
        )
        self.assertEqual(provider.calls, ["AAA"])
        self.assertEqual(result["covered_targets"], 1)
        self.assertEqual(result["remaining"], 0)


if __name__ == "__main__":
    unittest.main()
