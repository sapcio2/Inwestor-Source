from pathlib import Path
import unittest


class DecisionTimelineFiltersSafetyContractRC190JTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

    def test_existing_unified_timeline_contract_remains(self):
        self.assertIn("Historia decyzji i rechecków", self.js)
        self.assertIn('data-history-kind="SNAPSHOT"', self.js)
        self.assertIn('data-history-kind="RECHECK"', self.js)
        self.assertIn("unifiedDecisionTimeline(history)", self.js)

    def test_filters_do_not_call_network_refresh_or_trade(self):
        start = self.js.index('const historyFilters = root.querySelectorAll')
        end = self.js.index('export function renderCompositeDecisionDetailsError')
        block = self.js[start:end]
        for forbidden in ("fetch(", "refreshMarketData", "refreshFundamental", "createFairValueProposal", "order", "trade"):
            self.assertNotIn(forbidden, block)

    def test_filter_default_is_all_and_does_not_mutate_history(self):
        self.assertIn('class="decision-history-filter is-active" data-history-filter="ALL"', self.js)
        self.assertNotIn("history.items =", self.js)
        self.assertNotIn("history.rechecks =", self.js)


if __name__ == "__main__":
    unittest.main()
