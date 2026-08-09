import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_cleanup_is_presentational_only(self):
        start = JS.index("function decisionAttentionCompactSignal")
        end = JS.index("export function renderCompositeDecisionDetails", start)
        block = JS[start:end]
        for forbidden in ("fetch(", "recordDecisionRecheck(", "executeOrder(", "placeOrder("):
            self.assertNotIn(forbidden, block)

    def test_existing_navigation_remains(self):
        self.assertIn("data-show-decision-attention-details", JS)
        self.assertIn("Pokaż szczegóły", JS)

    def test_existing_detail_layers_remain(self):
        for token in (
            "renderDecisionTimelineTrendSeverity",
            "renderDecisionTimelineTrendAlertExplainability",
            "renderDecisionTimelineAttentionState",
            "renderUnifiedDecisionTimeline",
        ):
            self.assertIn(token, JS)

    def test_no_decision_rewrite(self):
        start = JS.index("function decisionAttentionCompactSignal")
        end = JS.index("export function renderCompositeDecisionDetails", start)
        block = JS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

if __name__ == "__main__":
    unittest.main()
