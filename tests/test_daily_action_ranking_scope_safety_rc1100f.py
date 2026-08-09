
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class DailyActionRankingScopeSafetyRC1100FTests(unittest.TestCase):
    def test_source_registry_is_memory_only(self):
        start = JS.index("const dailyActionSourceRegistry = new Map();")
        end = JS.index("const dailyActionLiveRegistry = new Map();", start)
        block = JS[start:end]
        for forbidden in ("localStorage", "sessionStorage", "fetch("):
            self.assertNotIn(forbidden, block)

    def test_source_registry_does_not_trigger_actions(self):
        start = JS.index("const dailyActionSourceRegistry = new Map();")
        end = JS.index("const dailyActionLiveRegistry = new Map();", start)
        block = JS[start:end]
        for forbidden in (
            "recordDecisionRecheck(",
            "refreshMarketData",
            "refreshFundamental",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)

    def test_source_registry_does_not_rewrite_decisions(self):
        start = JS.index("const dailyActionSourceRegistry = new Map();")
        end = JS.index("const dailyActionLiveRegistry = new Map();", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_previous_daily_action_contract_remains(self):
        for token in (
            "rankDailyActionItems",
            "renderDailyActionRanking",
            "normalizeDailyActionRankingRecords",
            "renderDailyActionLiveRanking",
            "openDailyActionInstrument",
        ):
            self.assertIn(token, JS if token != "openDailyActionInstrument" else (ROOT / "app/frontend/app.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
