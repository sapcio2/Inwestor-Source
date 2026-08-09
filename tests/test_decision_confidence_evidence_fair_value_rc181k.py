import unittest

from app.backend.decision_confidence import calculate_decision_confidence
from app.backend.decision_fair_value_alignment import apply_fair_value_alignment


class DecisionConfidenceEvidenceFairValueRC181kTests(unittest.TestCase):
    def _calc(self, **overrides):
        data = dict(
            coverage_pct=100,
            confidence_pct=95,
            data_quality_status="HIGH",
            decision_ready=True,
            conviction_agreement_pct=95,
            valuation_confidence_pct=90,
            valuation_available=True,
            evidence_quality="HIGH",
        )
        data.update(overrides)
        return calculate_decision_confidence(**data)

    def test_low_evidence_caps_otherwise_strong_confidence(self):
        result = self._calc(evidence_quality="LOW")
        self.assertLessEqual(result["decision_confidence_score"], 55.0)
        self.assertIn("jakość evidence: low", result["decision_confidence_limiting_factors"])

    def test_insufficient_evidence_is_stricter_gate(self):
        result = self._calc(evidence_quality="INSUFFICIENT")
        self.assertLessEqual(result["decision_confidence_score"], 40.0)

    def test_strong_fair_value_conflict_caps_confidence_without_changing_action(self):
        base = self._calc()
        result = apply_fair_value_alignment(base, valuation_signal="OVERVALUED", valuation_confidence_pct=90, priority_action="TOP_PICK")
        self.assertEqual(result["decision_confidence_valuation_alignment"], "CONFLICTS")
        self.assertLessEqual(result["decision_confidence_score"], 68.0)

    def test_supportive_fair_value_does_not_add_conflict_cap(self):
        base = self._calc()
        result = apply_fair_value_alignment(base, valuation_signal="UNDERVALUED", valuation_confidence_pct=90, priority_action="TOP_PICK")
        self.assertEqual(result["decision_confidence_valuation_alignment"], "SUPPORTS")
        self.assertGreater(result["decision_confidence_score"], 68.0)

    def test_low_confidence_fair_value_does_not_force_conflict_cap(self):
        base = self._calc(valuation_confidence_pct=40)
        result = apply_fair_value_alignment(base, valuation_signal="OVERVALUED", valuation_confidence_pct=40, priority_action="TOP_PICK")
        self.assertEqual(result["decision_confidence_valuation_alignment"], "CONFLICTS")
        self.assertEqual(result["decision_confidence_score"], base["decision_confidence_score"])


if __name__ == "__main__":
    unittest.main()
