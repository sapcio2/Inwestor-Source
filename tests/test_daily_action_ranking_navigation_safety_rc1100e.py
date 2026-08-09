
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_ui_only(self):
        start = APP.index("function openDailyActionInstrument")
        end = APP.index("document.addEventListener", start)
        block = APP[start:end]
        for forbidden in ("fetch(", "recordDecisionRecheck(", "refreshMarketData", "refreshFundamental", "placeOrder(", "executeOrder("):
            self.assertNotIn(forbidden, block)

    def test_no_decision_rewrite(self):
        start = APP.index("function openDailyActionInstrument")
        end = APP.index("document.addEventListener", start)
        block = APP[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_live_ranking_contract_remains(self):
        for token in ("dailyActionLiveRegistry", "renderDailyActionLiveRanking", "renderDailyActionRankingFromDecisionRecords", "rankDailyActionItems"):
            self.assertIn(token, DETAILS)

if __name__ == "__main__":
    unittest.main()
