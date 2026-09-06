from pathlib import Path
import unittest
class DividendCenter3ContractTests(unittest.TestCase):
    def test_route(self):
        s=Path("app/backend/routes/portfolio.py").read_text(); self.assertIn('"/portfolio/dividends/forecast"',s); self.assertIn("build_dividend_forecast",s); self.assertIn('user_id=int(identity.user["id"])',s)
    def test_frontend(self):
        s=Path("app/frontend/dividend_center.js").read_text(); self.assertIn("/api/v1/portfolio/dividends/forecast",s); self.assertIn("expected_gross",s); self.assertIn("last_buy_with_right",s); self.assertNotIn("0.19",s)
