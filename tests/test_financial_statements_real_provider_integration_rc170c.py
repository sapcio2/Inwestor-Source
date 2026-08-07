import sqlite3
import unittest
from unittest.mock import patch

from app.api.internal import InwestorAPI
from app.backend.financial_statement_provider import FinancialStatementTarget
from app.database.migrations import migrate


class FakeYahooProvider:
    name = "YAHOO_FINANCE"
    def fetch(self, target: FinancialStatementTarget, *, known_periods=None):
        return [{
            "period_end": "2025-12-31",
            "period_type": "ANNUAL",
            "currency": "USD",
            "revenue": 500.0,
            "net_income": 50.0,
            "source": self.name,
        }]


class FinancialStatementsRealProviderIntegrationRC170cTests(unittest.TestCase):
    def test_default_provider_hook_is_used(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            migrate(c)
            c.execute("""
                INSERT INTO market_intelligence_universe(
                    market,ticker,name,currency,provider_ticker,enabled,favorite,created_at,updated_at
                ) VALUES('USA','MSFT','Microsoft','USD','MSFT',1,0,'x','x')
            """)
            c.commit()
            api = InwestorAPI(connection=c)
            with patch(
                "app.api.internal.get_default_financial_statement_provider",
                return_value=FakeYahooProvider(),
            ):
                result = api.financial_statements_import_one(market="USA", ticker="MSFT")
            self.assertEqual(result["status"], "OK")
            self.assertEqual(result["saved_count"], 1)
            row = c.execute("SELECT source,revenue FROM financial_statements WHERE ticker='MSFT'").fetchone()
            self.assertEqual(row["source"], "YAHOO_FINANCE")
            self.assertEqual(row["revenue"], 500.0)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
