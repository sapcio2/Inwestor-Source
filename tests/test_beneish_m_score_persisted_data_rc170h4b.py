import sqlite3
import unittest

from app.backend.beneish import beneish_m_score
from app.backend.financial_statements import save_financial_statement
from app.database.migrations import migrate


class BeneishMScorePersistedDataRC170h4bTests(unittest.TestCase):
    def test_real_service_data_produces_complete_score(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            migrate(c)
            save_financial_statement(
                c, market="GPW", ticker="AAA", period_end="2024-12-31",
                period_type="ANNUAL", fiscal_year=2024, currency="PLN",
                revenue=1000, accounts_receivable=100, gross_profit=400,
                current_assets=300, property_plant_equipment=400,
                total_assets=1000, depreciation=40, sga_expense=120,
                total_liabilities=400, income_from_continuing_operations=90,
                operating_cash_flow=80,
            )
            save_financial_statement(
                c, market="GPW", ticker="AAA", period_end="2025-12-31",
                period_type="ANNUAL", fiscal_year=2025, currency="PLN",
                revenue=1200, accounts_receivable=144, gross_profit=420,
                current_assets=320, property_plant_equipment=430,
                total_assets=1100, depreciation=38, sga_expense=156,
                total_liabilities=500, income_from_continuing_operations=100,
                operating_cash_flow=85,
            )
            result = beneish_m_score(c, market="GPW", ticker="AAA")
            self.assertTrue(result["complete"])
            self.assertIsInstance(result["m_score"], float)
            self.assertIn(result["risk"], {"LOW", "WATCH", "HIGH"})
            self.assertEqual(len(result["breakdown"]), 8)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
