import sqlite3
import unittest

from app.backend.financial_statements import list_financial_statements, save_financial_statement
from app.database.migrations import migrate


class BeneishDataFieldsServiceRC170h4a1Tests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        migrate(self.c)

    def tearDown(self):
        self.c.close()

    def test_round_trip(self):
        saved = save_financial_statement(
            self.c, market="GPW", ticker="AAA",
            period_end="2025-12-31", period_type="ANNUAL",
            fiscal_year=2025, currency="PLN", revenue=1000,
            accounts_receivable=140, gross_profit=380,
            property_plant_equipment=420, depreciation=35,
            sga_expense=110, income_from_continuing_operations=92,
        )
        self.assertEqual(saved["gross_profit"], 380)
        row = list_financial_statements(self.c, market="GPW", ticker="AAA")["items"][0]
        self.assertEqual(row["accounts_receivable"], 140)
        self.assertEqual(row["gross_profit"], 380)
        self.assertEqual(row["property_plant_equipment"], 420)
        self.assertEqual(row["depreciation"], 35)
        self.assertEqual(row["sga_expense"], 110)
        self.assertEqual(row["income_from_continuing_operations"], 92)

    def test_upsert_updates_new_fields(self):
        kwargs = dict(
            market="GPW", ticker="AAA",
            period_end="2025-12-31", period_type="ANNUAL",
            fiscal_year=2025, currency="PLN",
        )
        save_financial_statement(self.c, **kwargs, gross_profit=350)
        save_financial_statement(self.c, **kwargs, gross_profit=410)
        row = list_financial_statements(self.c, market="GPW", ticker="AAA")["items"][0]
        self.assertEqual(row["gross_profit"], 410)


if __name__ == "__main__":
    unittest.main()
