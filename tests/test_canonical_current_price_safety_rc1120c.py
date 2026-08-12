from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "app/backend/composite_rating_service.py").read_text(encoding="utf-8").lower()

class CanonicalCurrentPriceSafetyRC1120cTests(unittest.TestCase):
    def test_no_quote_or_fair_value_mutations(self):
        for forbidden in (
            "update quotes",
            "insert into quotes",
            "delete from quotes",
            "update fair_value_proposals",
            "delete from fair_value_proposals",
        ):
            self.assertNotIn(forbidden, SOURCE)

    def test_no_trading_side_effects(self):
        for forbidden in ("place_order", "execute_order", "pending_orders"):
            self.assertNotIn(forbidden, SOURCE)

if __name__ == "__main__":
    unittest.main()
