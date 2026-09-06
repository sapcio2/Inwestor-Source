import unittest
from pathlib import Path
from app.backend.application import create_app


class DividendCenter4ContractTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_openapi_history_endpoint_documented(self):
        op = create_app().openapi()["paths"]["/api/v1/portfolio/dividends/history"]["get"]
        self.assertTrue(op.get("summary"))
        self.assertTrue(op.get("description"))
        self.assertEqual(op.get("operationId"), "portfolio.dividends.history")

    def test_frontend_fetches_market_history(self):
        js = (self.root / "app/frontend/dividend_center.js").read_text(encoding="utf-8")
        self.assertIn('/api/v1/portfolio/dividends/history', js)
        self.assertIn('this.marketHistory', js)
        self.assertIn('latest_amount_per_share', js)

    def test_ui_explains_source_separation(self):
        html = (self.root / "app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn("Historia rynkowa dywidend", html)
        self.assertIn("YFinance", html)
        self.assertIn("XTB", html)
