from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_backend_reused(self):
        route=Path("app/backend/routes/market_intelligence.py").read_text(encoding="utf-8")
        engine=Path("app/backend/financial_statements.py").read_text(encoding="utf-8")
        self.assertIn('"/financial-statements/import-coverage"',route)
        self.assertIn("def import_financial_statements_coverage(",engine)
        self.assertIn("retry_deferred",engine)
    def test_resume(self):
        front=Path("app/frontend/financial_statements.js").read_text(encoding="utf-8")
        self.assertIn("zapisany postęp zostanie zachowany",front)
        self.assertIn("await new Promise",front)
if __name__=="__main__": unittest.main()
