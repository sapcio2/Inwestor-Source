import unittest

from app.backend.financial_statement_provider import (
    FinancialStatementTarget,
    YahooFinanceFinancialStatementProvider,
)


class FinancialStatementProviderUrlRC180f2Tests(unittest.TestCase):
    def test_fetch_uses_normalized_symbol_in_yahoo_url(self):
        seen = []

        def transport(url, timeout):
            seen.append(url)
            return {"timeseries": {"result": [], "error": None}}

        provider = YahooFinanceFinancialStatementProvider(
            transport=transport,
            cache_ttl=0,
        )
        provider.fetch(
            FinancialStatementTarget(
                market="GPW",
                ticker="PZU",
                provider_ticker="PZU.PL",
            )
        )

        self.assertEqual(len(seen), 2)
        self.assertTrue(all("/PZU.WA?" in url for url in seen))
        self.assertTrue(all("symbol=PZU.WA" in url for url in seen))
        self.assertTrue(all("PZU.PL" not in url for url in seen))


if __name__ == "__main__":
    unittest.main()
