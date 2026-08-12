import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "app/backend/composite_rating_service.py").read_text(encoding="utf-8")

class CanonicalCurrentPriceBehaviorRC1120cTests(unittest.TestCase):
    def test_module_parses(self):
        ast.parse(SOURCE)

    def test_context_reads_decision_valuation(self):
        self.assertIn(
            '"current_price": decision_valuation.get("market_price") or decision_valuation.get("current_price")',
            SOURCE,
        )

    def test_old_quote_time_query_removed(self):
        old = '"SELECT quote_time FROM quotes WHERE UPPER(ticker)=UPPER(?) ORDER BY quote_time DESC LIMIT 1"'
        self.assertNotIn(old, SOURCE)

    def test_fallback_to_valuation_price_remains(self):
        self.assertIn(
            'canonical_price = quote_context.get("current_price") or valuation_price',
            SOURCE,
        )

if __name__ == "__main__":
    unittest.main()
