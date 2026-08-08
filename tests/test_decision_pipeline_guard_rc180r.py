import unittest
from app.backend.decision_pipeline_guard import apply_decision_pipeline_guard

class DecisionPipelineGuardTests(unittest.TestCase):
    def test_insufficient_without_hard_risk_becomes_wait_monitor(self):
        r=apply_decision_pipeline_guard({"coverage_pct":40,"confidence_pct":35,"financial_health_score":60},
            priority_action="TOP_PICK",queue_action="ANALYZE_NOW")
        self.assertEqual((r["priority_action"],r["queue_action"]),("WAIT","MONITOR"))
        self.assertFalse(r["decision_ready"])

    def test_low_caps_execution_at_review(self):
        r=apply_decision_pipeline_guard({"coverage_pct":70,"confidence_pct":50,"financial_health_score":60},
            priority_action="TOP_PICK",queue_action="ANALYZE_NOW")
        self.assertEqual((r["priority_action"],r["queue_action"]),("TOP_PICK","REVIEW"))

    def test_hard_financial_risk_wins(self):
        r=apply_decision_pipeline_guard({"coverage_pct":30,"confidence_pct":30,"financial_health_score":20},
            priority_action="WAIT",queue_action="MONITOR")
        self.assertEqual((r["priority_action"],r["queue_action"]),("AVOID","SKIP"))
        self.assertTrue(r["hard_financial_risk"])

    def test_high_quality_preserves_action(self):
        r=apply_decision_pipeline_guard({"coverage_pct":100,"confidence_pct":80,"financial_health_score":70},
            priority_action="TOP_PICK",queue_action="ANALYZE_NOW")
        self.assertEqual((r["priority_action"],r["queue_action"]),("TOP_PICK","ANALYZE_NOW"))
        self.assertTrue(r["decision_ready"])
