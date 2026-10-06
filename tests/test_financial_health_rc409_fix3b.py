import sqlite3
import unittest
from app.database.migrations import migrate
from app.backend.financial_statements import import_financial_statements_for_target, save_financial_statement

class Provider:
    name="RC409_FIX3B_TEST"
    def __init__(self,reports):
        self.reports=list(reports)
    def fetch(self,target,known_periods=None):
        return list(self.reports)

class FinancialHealthRC409Fix3BTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.assertEqual(migrate(self.c),409)
    def tearDown(self):
        self.c.close()

    def test_schema_and_round_trip(self):
        cols={r[1] for r in self.c.execute("PRAGMA table_info(financial_statements)")}
        self.assertIn("retained_earnings",cols)
        self.assertIn("weighted_average_shares_diluted",cols)
        row=save_financial_statement(self.c,market="GPW",ticker="AAA",
            period_end="2025-12-31",period_type="ANNUAL",revenue=1000,
            retained_earnings=321,weighted_average_shares_diluted=123456,source="TEST")
        self.assertEqual(row["retained_earnings"],321)
        self.assertEqual(row["weighted_average_shares_diluted"],123456)

    def test_enrichment_preserves_existing_data(self):
        save_financial_statement(self.c,market="GPW",ticker="AAA",
            period_end="2025-12-31",period_type="ANNUAL",revenue=1000,
            net_income=100,source="ORIGINAL")
        p=Provider([{"period_end":"2025-12-31","period_type":"ANNUAL",
            "revenue":999999,"net_income":None,"retained_earnings":250,
            "weighted_average_shares_diluted":100000,"source":"YAHOO"}])
        result=import_financial_statements_for_target(self.c,provider=p,market="GPW",ticker="AAA")
        self.assertEqual(result["status"],"OK")
        row=self.c.execute("SELECT revenue,net_income,retained_earnings,weighted_average_shares_diluted,source FROM financial_statements WHERE market='GPW' AND ticker='AAA'").fetchone()
        self.assertEqual(row,(1000,100,250,100000,"ORIGINAL"))

    def test_enrichment_does_not_replace_existing_new_values(self):
        save_financial_statement(self.c,market="GPW",ticker="AAA",
            period_end="2025-12-31",period_type="ANNUAL",
            retained_earnings=111,weighted_average_shares_diluted=222,source="ORIGINAL")
        p=Provider([{"period_end":"2025-12-31","period_type":"ANNUAL",
            "retained_earnings":999,"weighted_average_shares_diluted":888}])
        import_financial_statements_for_target(self.c,provider=p,market="GPW",ticker="AAA")
        row=self.c.execute("SELECT retained_earnings,weighted_average_shares_diluted FROM financial_statements WHERE market='GPW' AND ticker='AAA'").fetchone()
        self.assertEqual(row,(111,222))

if __name__ == "__main__":
    unittest.main()
