import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class DailyActionRegistryWiringHotfixSafetyTests(unittest.TestCase):
    def _render_head(self):
        start = JS.index("export function renderCompositeDecisionDetails(root, data, history = null)")
        end = JS.index("  root.innerHTML = `", start)
        return JS[start:end]

    def test_wiring_change_is_local(self):
        block = self._render_head()
        self.assertIn("registerDailyActionLiveDecision(data);", block)
        for forbidden in (
            "fetch(",
            "localStorage?.setItem",
            "placeOrder(",
            "executeOrder(",
            "refreshMarketData",
            "refreshFundamental",
        ):
            self.assertNotIn(forbidden, block)

    def test_no_cash_dependency_added(self):
        block = self._render_head().lower()
        for forbidden in ("available_cash", "buying_power", "cash_balance", "reserve_pct"):
            self.assertNotIn(forbidden, block)

    def test_empty_fallback_remains(self):
        self.assertIn("Brak pozycji do oceny", JS)

if __name__ == "__main__":
    unittest.main()
