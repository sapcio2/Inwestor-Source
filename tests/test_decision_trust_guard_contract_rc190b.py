import unittest
from pathlib import Path

from app.backend.composite_decision_details import build_composite_decision_details
from app.backend.schemas import CompositeDecisionDetailsResponse


class DecisionTrustGuardContractRC190BTests(unittest.TestCase):
    def test_schema_exposes_trust_guard(self):
        fields = CompositeDecisionDetailsResponse.model_fields
        for name in (
            "decision_trust_status", "decision_trust_label", "decision_trust_summary",
            "decision_trusted_for_action", "decision_trust_action", "decision_trust_reasons",
        ):
            self.assertIn(name, fields)

    def test_details_wires_trust_guard_without_changing_priority(self):
        composite = {
            "market": "GPW", "ticker": "AAA", "rating": "GOOD",
            "coverage_pct": 100, "confidence_pct": 80,
            "available_components": 4, "total_components": 4,
            "components": [], "diagnostics": [],
            "recency_context": {},
        }
        result = build_composite_decision_details(
            composite,
            priority_action="WATCH", priority_reason="test",
            queue_action="MONITOR",
        )
        self.assertEqual("WATCH", result["priority_action"])
        self.assertIn(result["decision_trust_status"], {"LIMITED", "CAUTION", "TRUSTED", "RECHECK_REQUIRED"})

    def test_frontend_renders_trust_guard(self):
        text = Path("app/frontend/composite_decision_details.js").read_text()
        self.assertIn('data-signal="trust"', text)
        self.assertIn('decision-trust-guard', text)
        self.assertIn('function decisionTrustReadinessLabel', text)
        self.assertIn('decision_trust_status', text)
        self.assertNotIn('MOŻNA UŻYĆ DO DZIAŁANIA', text)
