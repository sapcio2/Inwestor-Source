import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")


class DailyActionWorkflowPersistenceSafetyRC1110cTests(unittest.TestCase):
    def _persistence_block(self):
        start = APP.index('function persistDailyActionWorkflowState(value, symbol = "")')
        end = APP.index('document.addEventListener("click"', start)
        return APP[start:end]

    def test_no_backend_or_trading_side_effects(self):
        block = self._persistence_block()
        for forbidden in (
            "fetch(",
            "placeOrder(",
            "executeOrder(",
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
        ):
            self.assertNotIn(forbidden, block)

    def test_no_decision_or_score_mutation(self):
        block = self._persistence_block()
        for forbidden in (
            "priority_action =",
            "decision =",
            "score =",
            "recommendation =",
        ):
            self.assertNotIn(forbidden, block)

    def test_local_storage_is_the_only_persistence_layer_here(self):
        block = self._persistence_block()
        self.assertIn("localStorage", block)
        self.assertNotIn("sessionStorage", block)

    def test_no_mutation_observer_dependency(self):
        self.assertNotIn("dailyActionWorkflowObserver", APP)


if __name__ == "__main__":
    unittest.main()
