import unittest

from app.backend.decision_explainability import build_decision_explanation


class DecisionExplainabilityRC181mTests(unittest.TestCase):
    def test_explanation_collects_pros_risks_fair_value_and_confidence(self):
        out = build_decision_explanation(
            priority_action="TOP_PICK", priority_label="TOP PICK",
            decision_summary="Mocny kandydat.", decision_confidence_score=82,
            decision_confidence_label="WYSOKIE", evidence_quality="HIGH",
            valuation_alignment="SUPPORTS", valuation_summary="Fair Value daje 24% potencjału.",
            final_quality_status="CONSISTENT", final_quality_summary="Sygnały są spójne.",
            positive_evidence=[{"reason": "Wzrost zysków"}], strengths=["Jakość: mocny filar."],
            negative_evidence=[], contradictions=[], risk_flags=[], weaknesses=[],
        )
        self.assertEqual(out["decision_explanation_action"], "TOP_PICK")
        self.assertIn("Dlaczego TOP PICK?", out["decision_explanation_headline"])
        self.assertIn("Wzrost zysków", out["decision_explanation_pros"])
        self.assertIn("SUPPORTS", out["decision_explanation_fair_value"])
        self.assertIn("82.0/100", out["decision_explanation_confidence"])

    def test_explanation_does_not_mutate_decision_and_prioritizes_contradictions(self):
        out = build_decision_explanation(
            priority_action="WATCH", priority_label="OBSERWUJ",
            decision_summary="Obserwuj.", decision_confidence_score=71,
            decision_confidence_label="ŚREDNIE", evidence_quality="MEDIUM",
            valuation_alignment="CONFLICTS", valuation_summary="FV poniżej kursu.",
            final_quality_status="CONFLICTED", final_quality_summary="Występuje konflikt.",
            contradictions=["Fair Value jest sprzeczne z decyzją"], risk_flags=["Słaby filar"],
        )
        self.assertEqual(out["decision_explanation_action"], "WATCH")
        self.assertEqual(out["decision_explanation_quality_status"], "CONFLICTED")
        self.assertEqual(out["decision_explanation_risks"][0], "Fair Value jest sprzeczne z decyzją")
