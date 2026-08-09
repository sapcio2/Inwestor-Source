import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class DecisionAttentionCompactSignalSafetyRC190STests(unittest.TestCase):
    def test_compact_signal_is_read_only(self):
        start = JS.index("function decisionAttentionCompactSignal(history)")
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

    def test_compact_signal_does_not_rewrite_decision(self):
        start = JS.index("function decisionAttentionCompactSignal(history)")
        end = JS.index("function renderDecisionTimelineTrendSummary", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_detailed_attention_layers_remain_available(self):
        for token in (
            "renderDecisionTimelineAttentionState",
            "renderDecisionTimelineTrendSeverity",
            "renderDecisionTimelineTrendAlertExplainability",
            "renderUnifiedDecisionTimeline",
        ):
            self.assertIn(token, JS)


if __name__ == "__main__":
    unittest.main()
