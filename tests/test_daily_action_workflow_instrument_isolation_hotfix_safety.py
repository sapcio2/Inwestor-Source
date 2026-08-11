import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class DailyActionWorkflowInstrumentIsolationHotfixSafetyTests(unittest.TestCase):
    def test_storage_keys_unchanged(self):
        self.assertIn('"inwestor.dailyActionWorkflowStateBySymbol.v2"', JS)
        self.assertIn('"inwestor.dailyActionWorkflowContextBySymbol.v1"', JS)

    def test_history_wiring_remains(self):
        self.assertIn("Array.isArray(history?.items)", JS)
        self.assertIn("history: dailyActionHistory", JS)

    def test_selection_has_no_side_effects(self):
        start = JS.index(
            'function renderDailyActionWorkflowFoundation(items = [], activeSymbol = "")'
        )
        end = JS.index("function renderDailyActionRanking(", start)
        block = JS[start:end].lower()
        for forbidden in ("fetch(", "placeorder(", "executeorder(", "sqlite", "buying_power"):
            self.assertNotIn(forbidden, block)

if __name__ == "__main__":
    unittest.main()
