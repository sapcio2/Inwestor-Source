import unittest
from app.data.watchlist_groups.wig20 import WIG20

class WIG20ErsteBankPolskaRC180ZTests(unittest.TestCase):
    def test_wig20_has_20_unique_tickers(self):
        tickers = [company.ticker for company in WIG20.companies]
        self.assertEqual(len(tickers), 20)
        self.assertEqual(len(set(tickers)), 20)

    def test_erste_bank_polska_uses_ebp(self):
        companies = {company.ticker: company.name for company in WIG20.companies}
        self.assertNotIn("EBS", companies)
        self.assertIn("EBP", companies)
        self.assertEqual(companies["EBP"], "Erste Bank Polska")

    def test_modivo_fix_is_preserved(self):
        companies = {company.ticker: company.name for company in WIG20.companies}
        self.assertNotIn("CCC", companies)
        self.assertEqual(companies.get("MDV"), "Modivo")

if __name__ == "__main__":
    unittest.main()
