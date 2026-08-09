import unittest

from app.backend.decision_final_quality import evaluate_final_decision_quality


class FinalDecisionQualityRC181lTests(unittest.TestCase):
    def _quality(self, **overrides):
        data = dict(
            priority_action="TOP_PICK",
            decision_confidence_score=82,
            evidence_quality="HIGH",
            valuation_alignment="SUPPORTS",
            valuation_confidence_pct=90,
            decision_ready=True,
            hard_financial_risk=False,
            weaknesses=[],
        )
        data.update(overrides)
        return evaluate_final_decision_quality(**data)

    def test_consistent_decision_has_no_contradictions(self):
        result = self._quality()
        self.assertEqual(result["final_decision_quality_status"], "CONSISTENT")
        self.assertEqual(result["final_decision_contradictions"], [])

    def test_high_confidence_fair_value_conflict_is_explicit(self):
        result = self._quality(valuation_alignment="CONFLICTS")
        self.assertEqual(result["final_decision_quality_status"], "CONFLICTED")
        self.assertTrue(any("Fair Value" in x for x in result["final_decision_contradictions"]))

    def test_low_confidence_fair_value_conflict_does_not_become_hard_contradiction(self):
        result = self._quality(valuation_alignment="CONFLICTS", valuation_confidence_pct=40)
        self.assertEqual(result["final_decision_quality_status"], "CONSISTENT")
        self.assertEqual(result["final_decision_contradictions"], [])

    def test_insufficient_evidence_forces_caution(self):
        result = self._quality(evidence_quality="INSUFFICIENT", decision_confidence_score=40)
        self.assertEqual(result["final_decision_quality_status"], "CAUTION")
        self.assertTrue(result["final_decision_risk_flags"])

    def test_hard_financial_risk_is_blocked_and_never_changes_action(self):
        result = self._quality(hard_financial_risk=True)
        self.assertEqual(result["final_decision_quality_status"], "BLOCKED")
        self.assertNotIn("priority_action", result)
        self.assertTrue(any("krytycznym ryzykiem" in x.lower() for x in result["final_decision_contradictions"]))

    def test_multiple_weaknesses_surface_as_risk_without_inventing_contradiction(self):
        result = self._quality(weaknesses=["A", "B"])
        self.assertEqual(result["final_decision_quality_status"], "CAUTION")
        self.assertEqual(result["final_decision_contradictions"], [])
        self.assertTrue(any("dwa słabe filary" in x for x in result["final_decision_risk_flags"]))


if __name__ == "__main__":
    unittest.main()
