from pathlib import Path
import unittest


class DCFWebRC170fTests(unittest.TestCase):
    def test_frontend_contract(self):
        html = Path("app/frontend/index.html").read_text()
        app = Path("app/frontend/app.js").read_text()
        api = Path("app/frontend/api.js").read_text()
        module = Path("app/frontend/financial_statements.js").read_text()
        self.assertIn("RC1.7.0g", html)
        self.assertIn("DCF Valuation Engine", html)
        self.assertIn("dcf-form", html)
        self.assertIn('version: "RC1.7.0g"', app)
        self.assertIn("/fair-value/dcf/", api)
        self.assertIn("runDCF", module)
        self.assertIn("renderDCF", module)

    def test_backend_contract(self):
        routes = Path("app/backend/routes/fair_value.py").read_text()
        schemas = Path("app/backend/schemas.py").read_text()
        fair_value = Path("app/backend/fair_value.py").read_text()
        self.assertIn('"/dcf/{market}/{ticker}"', routes)
        self.assertIn("DCFValuationResponse", schemas)
        self.assertIn("'model':'DCF'", fair_value)


if __name__ == "__main__":
    unittest.main()
