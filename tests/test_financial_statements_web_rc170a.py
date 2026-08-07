from pathlib import Path
import unittest


class FinancialStatementsWebRC170aTests(unittest.TestCase):
    def test_frontend_contract(self):
        html = Path("app/frontend/index.html").read_text()
        app = Path("app/frontend/app.js").read_text()
        api = Path("app/frontend/api.js").read_text()
        module = Path("app/frontend/financial_statements.js").read_text()
        for token in ("RC1.7.0a", "financial-statements-view", "financial-statements-items-body"):
            self.assertIn(token, html)
        self.assertIn('version: "RC1.7.0a"', app)
        self.assertIn("/api/v1/market-intelligence/financial-statements", api)
        self.assertIn("FinancialStatementsView", module)

    def test_backend_contract(self):
        routes = Path("app/backend/routes/market_intelligence.py").read_text()
        schemas = Path("app/backend/schemas.py").read_text()
        migrations = Path("app/database/migrations.py").read_text()
        self.assertIn('"/financial-statements"', routes)
        self.assertIn("FinancialStatementListResponse", schemas)
        self.assertIn("CREATE TABLE IF NOT EXISTS financial_statements", migrations)


if __name__ == "__main__":
    unittest.main()
