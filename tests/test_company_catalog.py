import unittest

from app.data.company_catalog import (
    CompanyInfo,
    get_company,
    get_industry,
    get_sector,
    has_company,
    normalize_ticker,
)


class CompanyCatalogTest(unittest.TestCase):
    def test_normalize_ticker_strips_and_uppercases(self):
        self.assertEqual(normalize_ticker("  aapl  "), "AAPL")

    def test_get_company_returns_company_info(self):
        company = get_company("AAPL")

        self.assertIsInstance(company, CompanyInfo)
        self.assertEqual(company.ticker, "AAPL")
        self.assertEqual(company.name, "Apple")
        self.assertEqual(company.market, "USA")
        self.assertEqual(company.currency, "USD")
        self.assertEqual(company.country, "USA")
        self.assertEqual(company.sector, "Technology")
        self.assertEqual(company.industry, "Consumer Electronics")

    def test_lookup_is_case_insensitive(self):
        self.assertEqual(get_company("  pzu  "), get_company("PZU"))

    def test_alias_resolves_to_canonical_company(self):
        company = get_company("GOOGC")

        self.assertIsNotNone(company)
        self.assertEqual(company.ticker, "GOOGL")
        self.assertIn("GOOGC", company.aliases)

    def test_dotted_ticker_alias_is_supported(self):
        self.assertEqual(get_company("BRK-B"), get_company("BRK.B"))

    def test_sector_and_industry_helpers(self):
        self.assertEqual(get_sector("KGH"), "Basic Materials")
        self.assertEqual(get_industry("KGH"), "Copper")

    def test_unknown_ticker_returns_safe_defaults(self):
        self.assertIsNone(get_company("BRAK"))
        self.assertFalse(has_company("BRAK"))
        self.assertEqual(get_sector("BRAK"), "")
        self.assertEqual(get_industry("BRAK"), "")

    def test_has_company_accepts_aliases(self):
        self.assertTrue(has_company("GOOG"))
        self.assertTrue(has_company("GOOGL"))
        self.assertTrue(has_company("GOOGC"))


if __name__ == "__main__":
    unittest.main()
