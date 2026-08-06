import sqlite3
import unittest

from app.backend.market_intelligence import intelligence_status, list_fundamentals, refresh_one
from app.database.db import init_schema


class FakeProvider:
    name = "TEST"

    def fetch(self, symbol):
        return {
            "pe": 10.0,
            "pb": 2.0,
            "ev_ebitda": 7.0,
            "roe": 15.0,
            "net_margin": 8.0,
            "revenue_growth": 5.0,
            "earnings_growth": 6.0,
            "debt_to_equity": 20.0,
            "free_cash_flow": 100.0,
            "total_revenue": 1000.0,
            "net_income": 100.0,
            "fundamental_score": 75,
            "fundamental_rating": "MOCNE",
            "source": "TEST",
        }


class MarketIntelligenceUniverseCacheCompatibilityRC160fTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        init_schema(self.connection)
        self.connection.execute(
            "INSERT INTO instruments(ticker,ticker_full,name,market,currency) VALUES(?,?,?,?,?)",
            ("AAA", "AAA.WA", "Alpha", "GPW", "PLN"),
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_explicit_refresh_enrolls_instrument_and_updates_cache_count(self):
        result = refresh_one(
            self.connection,
            market="GPW",
            ticker="AAA",
            provider=FakeProvider(),
        )
        self.assertEqual(result["updated"], 1)
        self.assertEqual(list_fundamentals(self.connection)["total"], 1)
        self.assertEqual(intelligence_status(self.connection)["cached_count"], 1)
        row = self.connection.execute(
            "SELECT enabled,source FROM market_intelligence_universe WHERE market='GPW' AND ticker='AAA'"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["enabled"], 1)
        self.assertEqual(row["source"], "REFRESH")


if __name__ == "__main__":
    unittest.main()
