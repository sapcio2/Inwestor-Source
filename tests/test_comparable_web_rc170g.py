from pathlib import Path
import unittest


class ComparableWebRC170gTests(unittest.TestCase):
    def test_frontend_contract(self):
        html = Path("app/frontend/index.html").read_text()
        app = Path("app/frontend/app.js").read_text()
        api = Path("app/frontend/api.js").read_text()
        module = Path("app/frontend/financial_statements.js").read_text()
        self.assertIn("RC1.7.0g", html)
        self.assertIn("Comparable Valuation Engine", html)
        self.assertIn("comparable-form", html)
        self.assertIn('version: "RC1.7.0g"', app)
        self.assertIn("/fair-value/comparables/", api)
        self.assertIn("runComparables", module)
        self.assertIn("renderComparables", module)

    def test_backend_contract(self):
        routes = Path("app/backend/routes/fair_value.py").read_text()
        schemas = Path("app/backend/schemas.py").read_text()
        fair = Path("app/backend/fair_value.py").read_text()
        self.assertIn('"/comparables/{market}/{ticker}"', routes)
        self.assertIn("ComparableValuationResponse", schemas)
        self.assertIn("'model':'COMPARABLES'", fair)


if __name__ == "__main__":
    unittest.main()
