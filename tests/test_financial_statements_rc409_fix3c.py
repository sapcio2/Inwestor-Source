import sqlite3
import unittest
from app.database.migrations import migrate
from app.backend.financial_statements import save_financial_statement

class FinancialStatementsRC409Fix3CRegressionTests(unittest.TestCase):
    def test_returned_dict_uses_query_cursor_column_order(self):
        c=sqlite3.connect(":memory:")
        try:
            self.assertEqual(migrate(c),409)
            row=save_financial_statement(
                c,market="GPW",ticker="FIX3C",period_end="2025-12-31",
                period_type="ANNUAL",currency="PLN",revenue=1234.0,
                retained_earnings=321.0,
                weighted_average_shares_diluted=456789.0,
                source="FIX3C_TEST")
            self.assertEqual(row["retained_earnings"],321.0)
            self.assertEqual(row["weighted_average_shares_diluted"],456789.0)
            self.assertEqual(row["source"],"FIX3C_TEST")
            self.assertEqual(row["revenue"],1234.0)
        finally:
            c.close()

if __name__=="__main__":
    unittest.main()
