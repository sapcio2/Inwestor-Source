from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class DividendCenter1Fix2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (ROOT / "app/frontend/dividend_center.js").read_text(encoding="utf-8")

    def test_normalizes_real_backend_date(self):
        self.assertIn("i.operation_time", self.js)

    def test_year_net_uses_normalized_date(self):
        self.assertIn('String(i.date||"").slice(0,4)===year', self.js)

    def test_company_fallbacks_are_preserved(self):
        self.assertIn("i.instrument", self.js)
        self.assertIn("i.company_name", self.js)

    def test_optional_share_fields_are_used_when_present(self):
        self.assertIn("i.quantity", self.js)
        self.assertIn("i.amount_per_share", self.js)

    def test_existing_readonly_endpoints_remain(self):
        self.assertIn('/api/v1/transactions/dividends?limit=500', self.js)
        self.assertIn('/api/v1/portfolio', self.js)

if __name__ == "__main__":
    unittest.main()
