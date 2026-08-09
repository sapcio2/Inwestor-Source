import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_navigation_helper_is_ui_only(self):
        start = APP.index("function focusDecisionAttentionDetails(button)")
        end = APP.index("document.addEventListener", start)
        block = APP[start:end]
        for forbidden in ("fetch(", "recordDecisionRecheck(", "executeOrder(", "placeOrder(", "refreshMarketData", "refreshFundamental"):
            self.assertNotIn(forbidden, block)

    def test_navigation_does_not_rewrite_decision(self):
        start = APP.index("function focusDecisionAttentionDetails(button)")
        end = APP.index("document.addEventListener", start)
        block = APP[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_existing_guidance_and_compact_signal_remain(self):
        self.assertIn("decisionAttentionCompactGuidance", JS)
        self.assertIn("decisionAttentionCompactSignal", JS)
        for token in ("STABILNIE", "OBSERWUJ", "WYMAGA UWAGI"):
            self.assertIn(token, JS)

if __name__ == "__main__":
    unittest.main()
