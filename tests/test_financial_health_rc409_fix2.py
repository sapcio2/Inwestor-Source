import unittest
from urllib.parse import parse_qs,urlparse
from app.backend.financial_statement_provider import FinancialStatementTarget,YahooFinanceFinancialStatementProvider
from app.database.migrations import TARGET_SCHEMA_VERSION
class FinancialHealthRC409Fix2Tests(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(TARGET_SCHEMA_VERSION,409)
    def test_metrics(self):
        def transport(url,timeout):
            types=parse_qs(urlparse(url).query)["type"][0]
            prefix="annual" if "annualRetainedEarnings" in types else "quarterly"
            date="2025-12-31" if prefix=="annual" else "2026-03-31"
            return {"timeseries":{"error":None,"result":[
                {prefix+"RetainedEarnings":[{"asOfDate":date,"currencyCode":"PLN","reportedValue":{"raw":123.0}}]},
                {prefix+"DilutedAverageShares":[{"asOfDate":date,"currencyCode":"PLN","reportedValue":{"raw":456.0}}]}
            ]}}
        p=YahooFinanceFinancialStatementProvider(transport=transport,clock=lambda:1800000000,cache_ttl=0)
        rows=p.fetch(FinancialStatementTarget(market="GPW",ticker="AAA",currency="PLN"))
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r["retained_earnings"]==123.0 for r in rows))
        self.assertTrue(all(r["weighted_average_shares_diluted"]==456.0 for r in rows))
if __name__=="__main__":
    unittest.main()
