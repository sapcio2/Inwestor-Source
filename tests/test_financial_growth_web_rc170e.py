from pathlib import Path
import unittest


class FinancialGrowthWebRC170eTests(unittest.TestCase):
    def test_frontend_contract(self):
        html = Path("app/frontend/index.html").read_text()
        app = Path("app/frontend/app.js").read_text()
        api = Path("app/frontend/api.js").read_text()
        module = Path("app/frontend/financial_statements.js").read_text()
        self.assertIn("RC1.7.0f", html)
        self.assertIn("Growth Analysis", html)
        self.assertIn("financial-growth-body", html)
        self.assertIn('version: "RC1.7.0f"', app)
        self.assertIn("/financial-growth/", api)
        self.assertIn("renderGrowth", module)

    def test_backend_contract(self):
        routes = Path("app/backend/routes/market_intelligence.py").read_text()
        schemas = Path("app/backend/schemas.py").read_text()
        self.assertIn('"/financial-growth/{market}/{ticker}/summary"', routes)
        self.assertIn('"/financial-growth/universe"', routes)
        self.assertIn("FinancialGrowthSummaryResponse", schemas)
        self.assertIn("FinancialGrowthHistoryResponse", schemas)


if __name__ == "__main__":
    unittest.main()
