import sqlite3
import unittest

from app.backend.financial_statement_provider import FinancialStatementTarget
from app.backend.financial_statements import (
    financial_statement_import_status,
    financial_statement_sync_history,
    import_financial_statements_for_target,
    import_financial_statements_universe,
    list_financial_statements,
)
from app.database.migrations import migrate


class FakeProvider:
    name = "FAKE"

    def fetch(self, target: FinancialStatementTarget, *, known_periods=None):
        return [
            {
                "period_end": "2025-12-31",
                "period_type": "ANNUAL",
                "fiscal_year": 2025,
                "currency": target.currency or "PLN",
                "revenue": 100.0,
                "ebitda": 20.0,
                "net_income": 10.0,
                "eps": 2.0,
                "source": self.name,
            }
        ]


class FailingProvider:
    name = "FAIL"

    def fetch(self, target, *, known_periods=None):
        raise RuntimeError("provider unavailable")


class FinancialStatementsImportEngineRC170bTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        migrate(self.c)

    def tearDown(self):
        self.c.close()

    def test_import_one_saves_new_period_and_history(self):
        result = import_financial_statements_for_target(
            self.c, provider=FakeProvider(), market="GPW", ticker="AAA", currency="PLN"
        )
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["saved_count"], 1)
        self.assertEqual(list_financial_statements(self.c)["total"], 1)
        self.assertEqual(financial_statement_sync_history(self.c)["total"], 1)

    def test_second_import_skips_known_period(self):
        first = import_financial_statements_for_target(
            self.c, provider=FakeProvider(), market="GPW", ticker="AAA", currency="PLN"
        )
        second = import_financial_statements_for_target(
            self.c, provider=FakeProvider(), market="GPW", ticker="AAA", currency="PLN"
        )
        self.assertEqual(first["saved_count"], 1)
        self.assertEqual(second["saved_count"], 0)
        self.assertEqual(second["skipped_count"], 1)

    def test_provider_failure_is_recorded_without_raising(self):
        result = import_financial_statements_for_target(
            self.c, provider=FailingProvider(), market="USA", ticker="AAA"
        )
        self.assertEqual(result["status"], "ERROR")
        self.assertIn("provider unavailable", result["error"])
        status = financial_statement_import_status(self.c)
        self.assertEqual(status["failed_syncs"], 1)

    def test_universe_batch_continues_and_aggregates(self):
        self.c.execute(
            """
            INSERT INTO market_intelligence_universe(
                market,ticker,name,currency,provider_ticker,enabled,favorite,created_at,updated_at
            ) VALUES('GPW','AAA','A','PLN','AAA.WA',1,0,'x','x')
            """
        )
        self.c.commit()
        result = import_financial_statements_universe(self.c, provider=FakeProvider())
        self.assertEqual(result["targets"], 1)
        self.assertEqual(result["successful"], 1)
        self.assertEqual(result["saved_count"], 1)


if __name__ == "__main__":
    unittest.main()
