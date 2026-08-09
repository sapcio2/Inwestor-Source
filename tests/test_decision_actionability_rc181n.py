import unittest

from app.backend.decision_actionability import build_decision_actionability


class DecisionActionabilityRC181nTests(unittest.TestCase):
    def test_top_pick_consistent_produces_manual_action_without_mutating_decision(self):
        out = build_decision_actionability(
            priority_action="TOP_PICK",
            decision_ready=True,
            decision_confidence_score=84,
            evidence_quality="HIGH",
            valuation_alignment="SUPPORTS",
            valuation_potential_pct=22.0,
            final_quality_status="CONSISTENT",
            final_quality_recommendation="Utrzymaj kontrolę ryzyka.",
        )
        self.assertEqual(out["decision_actionability_action"], "TOP_PICK")
        self.assertEqual(out["decision_actionability_status"], "ACTIONABLE")
        self.assertIn("ręczny plan wejścia", out["decision_next_action"])
        self.assertTrue(out["decision_downgrade_triggers"])

    def test_conflicted_decision_requires_review_and_exposes_upgrade_triggers(self):
        out = build_decision_actionability(
            priority_action="WATCH",
            decision_ready=True,
            decision_confidence_score=66,
            evidence_quality="MEDIUM",
            valuation_alignment="CONFLICTS",
            valuation_potential_pct=-8.0,
            final_quality_status="CONFLICTED",
            final_quality_recommendation="Wyjaśnij konflikt Fair Value.",
            contradictions=["Fair Value jest sprzeczne z decyzją"],
        )
        self.assertEqual(out["decision_actionability_status"], "REVIEW_CONFLICT")
        self.assertIn("Fair Value jest sprzeczne", out["decision_watch_for"][0])
        self.assertTrue(any("Fair Value" in x for x in out["decision_upgrade_triggers"]))
        self.assertEqual(out["decision_actionability_action"], "WATCH")

    def test_not_ready_blocks_new_transaction_and_prioritizes_missing_data(self):
        out = build_decision_actionability(
            priority_action="WAIT",
            decision_ready=False,
            decision_confidence_score=41,
            evidence_quality="INSUFFICIENT",
            valuation_alignment="NEUTRAL",
            valuation_potential_pct=None,
            final_quality_status="BLOCKED",
            final_quality_recommendation="Uzupełnij dane.",
            missing_evidence=[{"reason": "Brak aktualnej wyceny"}],
        )
        self.assertEqual(out["decision_actionability_status"], "DATA_OR_RISK_BLOCK")
        self.assertIn("Nie podejmuj nowej transakcji", out["decision_next_action"])
        self.assertEqual(out["decision_watch_for"][0], "Brak aktualnej wyceny")
        self.assertTrue(any("decision_ready" in x for x in out["decision_upgrade_triggers"]))
