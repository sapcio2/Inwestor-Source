import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class DecisionCenterAttentionFinalIntegrationRC190WTests(unittest.TestCase):
    def test_freshness_and_trust_layers_remain(self):
        for token in (
            "decision_freshness_status",
            "decision_trust_status",
            "decision_refresh_status",
        ):
            self.assertIn(token, DETAILS)

    def test_recheck_and_history_layers_remain(self):
        for token in (
            "renderUnifiedDecisionTimeline",
            "decisionTimelineTrendSummary",
            "decisionTimelineTrendAlert",
        ):
            self.assertIn(token, DETAILS)

    def test_attention_layers_are_complete(self):
        for token in (
            "decisionTimelineTrendSeverity",
            "decisionTimelineTrendAlertExplainability",
            "decisionTimelineAttentionFingerprint",
            "renderDecisionTimelineAttentionState",
            "decisionAttentionCompactSignal",
            "decisionAttentionCompactGuidance",
            "renderDecisionAttentionCompactSignal",
        ):
            self.assertIn(token, DETAILS)

    def test_primary_and_detail_attention_roles_are_consistent(self):
        self.assertIn('data-attention-role="primary"', DETAILS)
        self.assertIn('data-attention-role="detail"', DETAILS)
        self.assertIn("Stan decyzji", DETAILS)
        self.assertIn("Szczegóły trendu", DETAILS)

    def test_navigation_from_compact_to_details_remains(self):
        self.assertIn("data-show-decision-attention-details", DETAILS)
        self.assertIn("focusDecisionAttentionDetails", APP)
        self.assertIn('[data-diagnostic-group="monitoring"]', APP)
        self.assertIn("[data-unified-decision-history]", APP)

    def test_attention_acknowledgement_lifecycle_remains(self):
        for token in (
            "decisionTrendAcknowledgements",
            "DECISION_TREND_ACK_STORAGE_KEY",
            "DECISION_TREND_ACK_TTL_MS",
            "cleanupDecisionTrendAcknowledgements",
            "acknowledgeDecisionTrendAlert",
        ):
            self.assertIn(token, APP)


if __name__ == "__main__":
    unittest.main()
