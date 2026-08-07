from pathlib import Path
import unittest


class FinancialStatementsRealProviderWebRC170cTests(unittest.TestCase):
    def test_web_contract(self):
        html = Path("app/frontend/index.html").read_text()
        app = Path("app/frontend/app.js").read_text()
        module = Path("app/frontend/financial_statements.js").read_text()
        self.assertIn("RC1.7.0c", html)
        self.assertIn("Yahoo Finance", html)
        self.assertIn('version: "RC1.7.0c"', app)
        self.assertIn("data-fs-import-one", module)
        self.assertIn("importOne(market, ticker", module)

    def test_backend_uses_yahoo_as_default_provider(self):
        provider = Path("app/backend/financial_statement_provider.py").read_text()
        internal = Path("app/api/internal.py").read_text()
        self.assertIn("YahooFinanceFinancialStatementProvider", provider)
        self.assertIn("query2.finance.yahoo.com", provider)
        self.assertIn("get_default_financial_statement_provider", internal)
        self.assertNotIn("provider = provider or NoopFinancialStatementProvider()", internal)


if __name__ == "__main__":
    unittest.main()
