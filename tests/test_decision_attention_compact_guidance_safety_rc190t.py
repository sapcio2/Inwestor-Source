import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_guidance_layer_is_read_only(self):
        start = JS.index("function decisionAttentionCompactGuidance(signal)")
        end = JS.index("function renderDecisionTimelineTrendSummary", start)
        block = JS[start:end]
        for forbidden in (
            "fetch(",
            "refreshMarketData",
            "refreshFundamental",
            "createFairValueProposal",
            "recordDecisionRecheck",
            "placeOrder",
            "executeOrder",
        ):
            self.assertNotIn(forbidden, block)

    def test_guidance_does_not_rewrite_decision(self):
        start = JS.index("function decisionAttentionCompactGuidance(signal)")
        end = JS.index("function renderDecisionTimelineTrendSummary", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_existing_compact_signal_remains(self):
        self.assertIn("function decisionAttentionCompactSignal(history)", JS)
        self.assertIn("function renderDecisionAttentionCompactSignal(history)", JS)
        for token in ("STABILNIE", "OBSERWUJ", "WYMAGA UWAGI"):
            self.assertIn(token, JS)

if __name__ == "__main__":
    unittest.main()
