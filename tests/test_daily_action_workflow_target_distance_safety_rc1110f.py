import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def _block(self):
        start = JS.index("function dailyActionWorkflowMarketPrice(item)")
        end = JS.index("function dailyActionWorkflowEscapeAttribute(value)", start)
        return JS[start:end]

    def test_signal_is_read_only(self):
        block = self._block()
        for forbidden in (
            "fetch(",
            "localStorage?.setItem",
            "placeOrder(",
            "executeOrder(",
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
        ):
            self.assertNotIn(forbidden, block)

    def test_signal_does_not_mutate_decision_or_ranking(self):
        block = self._block()
        for forbidden in (
            "priority_action =",
            "decision =",
            "score =",
            "recommendation =",
            ".sort(",
        ):
            self.assertNotIn(forbidden, block)

    def test_missing_market_price_is_explicit(self):
        block = self._block()
        self.assertIn('"NO_MARKET_PRICE"', block)
        self.assertIn("Brak bieżącego kursu w danych tego instrumentu.", block)

if __name__ == "__main__":
    unittest.main()
