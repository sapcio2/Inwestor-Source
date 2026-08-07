import unittest
from urllib.parse import parse_qs, urlparse

from app.backend.financial_statement_provider import (
    FinancialStatementTarget,
    YahooFinanceFinancialStatementProvider,
    yahoo_symbol,
)


def _payload(prefix):
    date = "2025-12-31" if prefix == "annual" else "2026-03-31"
    return {
        "timeseries": {
            "error": None,
            "result": [
                {f"{prefix}TotalRevenue": [{"asOfDate": date, "currencyCode": "PLN", "reportedValue": {"raw": 1000 if prefix == "annual" else 260}}]},
                {f"{prefix}NetIncome": [{"asOfDate": date, "currencyCode": "PLN", "reportedValue": {"raw": 120 if prefix == "annual" else 31}}]},
                {f"{prefix}FreeCashFlow": [{"asOfDate": date, "currencyCode": "PLN", "reportedValue": {"raw": 95 if prefix == "annual" else 24}}]},
            ],
        }
    }


class FinancialStatementsYahooProviderRC170cTests(unittest.TestCase):
    def test_symbol_mapping(self):
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="GPW", ticker="PKN")), "PKN.WA")
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="USA", ticker="MSFT")), "MSFT")
        self.assertEqual(
            yahoo_symbol(FinancialStatementTarget(market="GPW", ticker="PKN", provider_ticker="ORLEN.WA")),
            "ORLEN.WA",
        )

    def test_provider_normalizes_annual_and_quarterly(self):
        calls = []
        def transport(url, timeout):
            calls.append(url)
            types = parse_qs(urlparse(url).query)["type"][0]
            return _payload("annual" if "annualTotalRevenue" in types else "quarterly")

        provider = YahooFinanceFinancialStatementProvider(
            transport=transport, clock=lambda: 1_800_000_000, cache_ttl=300
        )
        rows = provider.fetch(FinancialStatementTarget(market="GPW", ticker="AAA", currency="PLN"))
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(rows), 2)
        annual = next(row for row in rows if row["period_type"] == "ANNUAL")
        quarterly = next(row for row in rows if row["period_type"] == "QUARTERLY")
        self.assertEqual(annual["revenue"], 1000.0)
        self.assertEqual(annual["net_income"], 120.0)
        self.assertEqual(annual["free_cash_flow"], 95.0)
        self.assertEqual(quarterly["revenue"], 260.0)
        self.assertEqual(annual["source"], "YAHOO_FINANCE")

    def test_ttl_cache_avoids_second_network_fetch(self):
        calls = 0
        def transport(url, timeout):
            nonlocal calls
            calls += 1
            types = parse_qs(urlparse(url).query)["type"][0]
            return _payload("annual" if "annualTotalRevenue" in types else "quarterly")

        provider = YahooFinanceFinancialStatementProvider(
            transport=transport, clock=lambda: 1_800_000_000, cache_ttl=300
        )
        target = FinancialStatementTarget(market="USA", ticker="MSFT")
        provider.fetch(target)
        provider.fetch(target)
        self.assertEqual(calls, 2)

    def test_provider_surfaces_yahoo_error(self):
        provider = YahooFinanceFinancialStatementProvider(
            transport=lambda url, timeout: {
                "timeseries": {"result": [], "error": {"description": "rate limited"}}
            }
        )
        with self.assertRaisesRegex(RuntimeError, "rate limited"):
            provider.fetch(FinancialStatementTarget(market="USA", ticker="MSFT"))


if __name__ == "__main__":
    unittest.main()
