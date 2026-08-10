
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")


class DailyActionSourceFeedWiringSafetyRC1100GTests(unittest.TestCase):
    def test_source_feed_is_frontend_only(self):
        # RC1.11.0c FIX2 scoped source-feed block
        start = APP.index("const DAILY_ACTION_SOURCE_SELECTORS")
        end = APP.index("function resolveDailyActionReadinessFocusTarget", start)
        block = APP[start:end]
        for forbidden in (
            "fetch(",
            "localStorage",
            "sessionStorage",
            "placeOrder(",
            "executeOrder(",
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
        ):
            self.assertNotIn(forbidden, block)
    def test_source_feed_does_not_rewrite_decisions(self):
        start = APP.index("const DAILY_ACTION_SOURCE_SELECTORS")
        end = APP.index("document.addEventListener", start)
        block = APP[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_event_receiver_is_read_only_registry_update(self):
        start = DETAILS.index("function handleDailyActionSourceRecordsEvent(event)")
        end = DETAILS.index("function clearDailyActionSourceRecords", start)
        block = DETAILS[start:end]

        self.assertIn("registerDailyActionSourceRecords(source, records)", block)
        for forbidden in ("fetch(", "placeOrder(", "executeOrder("):
            self.assertNotIn(forbidden, block)

    def test_previous_scope_contract_remains(self):
        for token in (
            "dailyActionSourceRegistry",
            "dailyActionCombinedDecisionRecords",
            "renderDailyActionLiveRanking",
        ):
            self.assertIn(token, DETAILS)


if __name__ == "__main__":
    unittest.main()
