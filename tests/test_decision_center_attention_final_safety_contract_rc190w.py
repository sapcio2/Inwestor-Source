import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class DecisionCenterAttentionFinalSafetyContractRC190WTests(unittest.TestCase):
    def test_attention_rendering_layer_is_read_only(self):
        start = DETAILS.index("function decisionTimelineTrendSummary")
        end = DETAILS.index("export function renderCompositeDecisionDetails", start)
        block = DETAILS[start:end]
        for forbidden in (
            "fetch(",
            "recordDecisionRecheck(",
            "placeOrder(",
            "executeOrder(",
            "refreshMarketData",
            "refreshFundamental",
        ):
            self.assertNotIn(forbidden, block)

    def test_attention_layer_does_not_rewrite_decision(self):
        start = DETAILS.index("function decisionTimelineTrendSummary")
        end = DETAILS.index("export function renderCompositeDecisionDetails", start)
        block = DETAILS[start:end]
        self.assertNotIn("priority_action =", block)
        self.assertNotIn("decision =", block)

    def test_navigation_helper_is_ui_only(self):
        start = APP.index("function focusDecisionAttentionDetails")
        end = APP.index("document.addEventListener", start)
        block = APP[start:end]
        for forbidden in (
            "fetch(",
            "recordDecisionRecheck(",
            "placeOrder(",
            "executeOrder(",
        ):
            self.assertNotIn(forbidden, block)

    def test_acknowledgement_is_local_ui_state(self):
        start = APP.index("const DECISION_TREND_ACK_STORAGE_KEY")
        end = APP.index("function decisionTrendAcknowledgementKey", start)
        block = APP[start:end]
        self.assertIn("localStorage", block)
        self.assertNotIn("fetch(", block)
        self.assertNotIn("recordDecisionRecheck(", block)

    def test_stable_state_does_not_require_acknowledgement(self):
        start = DETAILS.index('if (severity.level === "INFO")')
        end = DETAILS.index('data-attention-state="NEW"', start)
        stable_block = DETAILS[start:end]
        self.assertIn('data-attention-state="STABLE"', stable_block)
        self.assertNotIn("data-acknowledge-decision-trend", stable_block)


if __name__ == "__main__":
    unittest.main()
