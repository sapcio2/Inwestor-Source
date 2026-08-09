import unittest

from app.backend.decision_monitoring import build_decision_monitoring


class DecisionMonitoringRC181oTests(unittest.TestCase):
    def test_blocked_risk_requires_immediate_recheck(self):
        out = build_decision_monitoring(
            decision_ready=False, decision_confidence_score=45, evidence_quality="LOW",
            valuation_alignment="CONFLICTS", final_quality_status="BLOCKED",
            actionability_status="DATA_OR_RISK_BLOCK", hard_financial_risk=True,
        )
        self.assertEqual(out["decision_monitoring_status"], "REVIEW_REQUIRED")
        self.assertEqual(out["decision_monitoring_urgency"], "IMMEDIATE")
        self.assertTrue(out["decision_recheck_required"])
        self.assertTrue(any(x["kind"] == "RISK" for x in out["decision_change_triggers"]))

    def test_consistent_decision_is_monitored_without_changing_action(self):
        out = build_decision_monitoring(
            decision_ready=True, decision_confidence_score=82, evidence_quality="HIGH",
            valuation_alignment="SUPPORTS", final_quality_status="CONSISTENT",
            actionability_status="ACTIONABLE", upgrade_triggers=["Utrzymaj jakość danych"],
            downgrade_triggers=["Nowe ryzyko"], watch_for=["Raport kwartalny"],
        )
        self.assertEqual(out["decision_monitoring_status"], "MONITOR")
        self.assertFalse(out["decision_recheck_required"])
        self.assertGreaterEqual(len(out["decision_change_triggers"]), 4)

    def test_trigger_entries_have_stable_contract(self):
        out = build_decision_monitoring(
            decision_ready=True, decision_confidence_score=70, evidence_quality="MEDIUM",
            valuation_alignment="NEUTRAL", final_quality_status="CAUTION",
            actionability_status="WAIT_FOR_TRIGGER",
        )
        for item in out["decision_change_triggers"]:
            self.assertEqual(set(item), {"kind", "severity", "label"})
