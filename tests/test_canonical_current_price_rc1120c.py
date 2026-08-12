from pathlib import Path
import unittest
from app.backend import composite_rating_service as service

class CanonicalCurrentPriceRC1120cTests(unittest.TestCase):
    def setUp(self):
        self.source = Path(service.__file__).read_text(encoding="utf-8")

    def test_single_quote_row_for_price_and_time(self):
        self.assertIn("SELECT price, quote_time", self.source)
        self.assertIn("quote_context = _latest_quote_context()", self.source)
        self.assertIn('"quote_time": quote_context.get("quote_time") or ""', self.source)

    def test_decision_valuation_uses_canonical_price(self):
        self.assertIn('decision_valuation["market_price"] = canonical_price', self.source)
        self.assertIn('decision_valuation["current_price"] = canonical_price', self.source)
        self.assertIn("valuation=decision_valuation", self.source)

    def test_historical_price_is_preserved_in_payload(self):
        self.assertIn('decision_valuation["price_at_valuation"] = valuation_price', self.source)

if __name__ == "__main__":
    unittest.main()
