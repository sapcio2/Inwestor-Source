import sqlite3
import unittest

from app.backend.financial_statements import (
    financial_statements_status,
    list_financial_statements,
    save_financial_statement,
)
from app.database.migrations import migrate


class FinancialStatementsServiceRC170aTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        migrate(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_empty_cache_is_safe(self):
        status = financial_statements_status(self.connection)
        self.assertEqual(status["total"], 0)
        self.assertEqual(list_financial_statements(self.connection)["items"], [])

    def test_save_and_update_statement(self):
        save_financial_statement(
            self.connection, market="GPW", ticker="AAA",
            period_end="2025-12-31", period_type="ANNUAL",
            fiscal_year=2025, currency="PLN", revenue=100.0,
            ebitda=20.0, net_income=10.0, eps=2.0,
        )
        save_financial_statement(
            self.connection, market="GPW", ticker="AAA",
            period_end="2025-12-31", period_type="ANNUAL",
            fiscal_year=2025, currency="PLN", revenue=110.0,
            ebitda=22.0, net_income=11.0, eps=2.2,
        )
        data = list_financial_statements(self.connection)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["revenue"], 110.0)
        self.assertEqual(financial_statements_status(self.connection)["instruments"], 1)

    def test_period_filter_validation(self):
        with self.assertRaises(ValueError):
            list_financial_statements(self.connection, period_type="MONTHLY")


if __name__ == "__main__":
    unittest.main()
