import unittest
from urllib.parse import parse_qs, urlparse

from app.backend.financial_statement_provider import (
    FinancialStatementTarget,
    YahooFinanceFinancialStatementProvider,
)


MAP = {
    "AccountsReceivable": ("accounts_receivable", 140.0),
    "GrossProfit": ("gross_profit", 380.0),
    "NetPPE": ("property_plant_equipment", 420.0),
    "ReconciledDepreciation": ("depreciation", 35.0),
    "SellingGeneralAndAdministration": ("sga_expense", 110.0),
    "NetIncomeContinuousOperations": ("income_from_continuing_operations", 92.0),
}


def payload(prefix):
    return {
        "timeseries": {
            "error": None,
            "result": [
                {
                    f"{prefix}{yahoo}": [{
                        "asOfDate": "2025-12-31" if prefix == "annual" else "2026-03-31",
                        "currencyCode": "PLN",
                        "reportedValue": {"raw": value},
                    }]
                }
                for yahoo, (_, value) in MAP.items()
            ],
        }
    }


class BeneishYahooProviderRC170h4a1Tests(unittest.TestCase):
    def test_new_metrics_are_requested_and_normalized(self):
        seen = []
        def transport(url, timeout):
            types = parse_qs(urlparse(url).query)["type"][0]
            seen.append(types)
            prefix = "annual" if "annualAccountsReceivable" in types else "quarterly"
            return payload(prefix)

        provider = YahooFinanceFinancialStatementProvider(
            transport=transport, clock=lambda: 1_800_000_000, cache_ttl=0
        )
        rows = provider.fetch(FinancialStatementTarget(market="GPW", ticker="AAA", currency="PLN"))
        annual = next(row for row in rows if row["period_type"] == "ANNUAL")
        for yahoo, (normalized, expected) in MAP.items():
            self.assertTrue(any(f"annual{yahoo}" in value for value in seen))
            self.assertEqual(annual[normalized], expected)


if __name__ == "__main__":
    unittest.main()
