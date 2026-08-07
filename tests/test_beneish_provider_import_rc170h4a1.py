import sqlite3
import unittest

from app.backend.financial_statements import (
    import_financial_statements_for_target,
    list_financial_statements,
)
from app.database.migrations import migrate


class Provider:
    name = "TEST_BENEISH_PROVIDER"
    def fetch(self, target, *, known_periods=None):
        return [{
            "period_end": "2025-12-31",
            "period_type": "ANNUAL",
            "fiscal_year": 2025,
            "currency": "PLN",
            "revenue": 1000,
            "accounts_receivable": 140,
            "gross_profit": 380,
            "property_plant_equipment": 420,
            "depreciation": 35,
            "sga_expense": 110,
            "income_from_continuing_operations": 92,
            "source": self.name,
        }]


class BeneishProviderImportRC170h4a1Tests(unittest.TestCase):
    def test_pipeline_persists_fields(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            migrate(c)
            result = import_financial_statements_for_target(
                c, provider=Provider(), market="GPW", ticker="AAA", currency="PLN"
            )
            self.assertEqual(result["saved_count"], 1)
            row = list_financial_statements(c, market="GPW", ticker="AAA")["items"][0]
            self.assertEqual(row["accounts_receivable"], 140)
            self.assertEqual(row["gross_profit"], 380)
            self.assertEqual(row["property_plant_equipment"], 420)
            self.assertEqual(row["depreciation"], 35)
            self.assertEqual(row["sga_expense"], 110)
            self.assertEqual(row["income_from_continuing_operations"], 92)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
