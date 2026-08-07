from pathlib import Path
import unittest


class FinancialStatementsImportWebRC170bTests(unittest.TestCase):
    def test_web_contract(self):
        html = Path("app/frontend/index.html").read_text()
        app = Path("app/frontend/app.js").read_text()
        api = Path("app/frontend/api.js").read_text()
        module = Path("app/frontend/financial_statements.js").read_text()
        self.assertIn("RC1.7.0c", html)
        self.assertIn("financial-statements-import-universe", html)
        self.assertIn("financial-statements-import-status", html)
        self.assertIn('version: "RC1.7.0c"', app)
        self.assertIn("/financial-statements/import-universe", api)
        self.assertIn("importUniverse()", module)

    def test_backend_contract(self):
        routes = Path("app/backend/routes/market_intelligence.py").read_text()
        schemas = Path("app/backend/schemas.py").read_text()
        migrations = Path("app/database/migrations.py").read_text()
        self.assertIn('"/financial-statements/import/{market}/{ticker}"', routes)
        self.assertIn('"/financial-statements/import-universe"', routes)
        self.assertIn("FinancialStatementImportBatchResponse", schemas)
        self.assertIn("financial_statement_sync_history", migrations)


if __name__ == "__main__":
    unittest.main()
