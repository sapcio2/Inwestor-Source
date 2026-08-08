import sqlite3
import unittest

from app.database.db import init_schema
from app.backend.financial_statements import (
    import_financial_statements_coverage,
    save_financial_statement,
)


class FakeProvider:
    name = "FAKE"

    def __init__(self):
        self.targets = []

    def fetch(self, target, known_periods=None):
        self.targets.append((target.market, target.ticker, target.provider_ticker))
        return [
            {
                "period_end": "2025-12-31",
                "period_type": "ANNUAL",
                "revenue": 100.0,
                "net_income": 10.0,
                "free_cash_flow": 8.0,
                "total_assets": 200.0,
                "total_liabilities": 100.0,
                "current_assets": 80.0,
                "current_liabilities": 40.0,
                "source": "FAKE",
            },
            {
                "period_end": "2024-12-31",
                "period_type": "ANNUAL",
                "revenue": 90.0,
                "net_income": 9.0,
                "free_cash_flow": 7.0,
                "total_assets": 190.0,
                "total_liabilities": 95.0,
                "current_assets": 75.0,
                "current_liabilities": 38.0,
                "source": "FAKE",
            },
        ]


class FinancialCoverageServiceRC180kTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)
        now = "2026-08-08T12:00:00+00:00"
        for market, ticker, provider_ticker in [
            ("USA", "IBM", "IBM.US"),
            ("USA", "NVDA", "NVDA.US"),
            ("USA", "MSFT", "MSFT.US"),
            ("GPW", "PZU", "PZU.WA"),
        ]:
            self.conn.execute(
                """
                INSERT INTO market_intelligence_universe(
                    market,ticker,name,currency,provider_ticker,enabled,favorite,source,created_at,updated_at
                ) VALUES(?,?,?,?,?,1,0,'TEST',?,?)
                """,
                (market,ticker,ticker,"USD" if market=="USA" else "PLN",provider_ticker,now,now),
            )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_market_filter_and_batch_limit(self):
        provider = FakeProvider()
        result = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=2, min_annual_reports=2
        )
        self.assertEqual(result["eligible_targets"], 3)
        self.assertEqual(result["processed"], 2)
        self.assertEqual(result["remaining"], 1)
        self.assertEqual(len(provider.targets), 2)
        self.assertTrue(all(market == "USA" for market, _, _ in provider.targets))

    def test_already_covered_target_is_skipped(self):
        for year in (2024, 2025):
            save_financial_statement(
                self.conn,
                market="USA",
                ticker="IBM",
                period_end=f"{year}-12-31",
                period_type="ANNUAL",
                revenue=100,
                net_income=10,
                free_cash_flow=8,
                source="TEST",
            )
        provider = FakeProvider()
        result = import_financial_statements_coverage(
            self.conn, provider=provider, market="USA", limit=10, min_annual_reports=2
        )
        tickers = [ticker for _, ticker, _ in provider.targets]
        self.assertNotIn("IBM", tickers)
        self.assertEqual(result["already_covered"], 1)
