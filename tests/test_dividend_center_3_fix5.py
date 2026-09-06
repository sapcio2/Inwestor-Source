import unittest
from pathlib import Path


class DividendCenter3Fix5Tests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_portfolio_route_has_no_double_comma(self):
        text = (self.root / "app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        self.assertNotIn('operation_id="portfolio.dividends.forecast",,', text)

    def test_forecast_decorator_contains_description(self):
        text = (self.root / "app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        start = text.find('@router.get(')
        self.assertGreaterEqual(start, 0)
        idx = text.find("dividends/forecast", start)
        self.assertGreaterEqual(idx, 0)
        block_start = text.rfind("@router.get(", 0, idx)
        block_end = text.find(")\n", idx)
        block = text[block_start:block_end + 2]
        self.assertIn("description=", block)

    def test_legacy_no_guess_contract_matches_dc3(self):
        js = (self.root / "app/frontend/dividend_center.js").read_text(encoding="utf-8")
        t = (self.root / "tests/test_dividend_center_1_web_foundation.py").read_text(encoding="utf-8")
        phrase = "Brak potwierdzonych przyszłych dywidend GPW"
        self.assertIn(phrase, js)
        self.assertIn(phrase, t)


if __name__ == "__main__":
    unittest.main()
