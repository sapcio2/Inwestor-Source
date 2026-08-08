import unittest

from app.backend.decision_pipeline_guard import apply_decision_pipeline_guard
from app.backend.composite_rating_prioritization import classify_composite_priority
from app.backend.composite_action_queue import build_composite_action_queue


class HardVsSoftAvoidFix3Tests(unittest.TestCase):
    def test_soft_avoid_with_insufficient_data_becomes_wait_in_prioritization_mode(self):
        result = apply_decision_pipeline_guard(
            {
                "coverage_pct": 40,
                "confidence_pct": 35,
                "financial_health_score": 60,
            },
            priority_action="AVOID",
            queue_action="SKIP",
            explicit_data_quality=True,
            preserve_existing_avoid=False,
        )
        self.assertEqual(result["priority_action"], "WAIT")
        self.assertEqual(result["queue_action"], "MONITOR")
        self.assertFalse(result["hard_financial_risk"])

    def test_hard_avoid_remains_avoid_even_when_prioritization_allows_soft_override(self):
        result = apply_decision_pipeline_guard(
            {
                "coverage_pct": 40,
                "confidence_pct": 35,
                "financial_health_score": 20,
            },
            priority_action="AVOID",
            queue_action="SKIP",
            explicit_data_quality=True,
            preserve_existing_avoid=False,
        )
        self.assertEqual(result["priority_action"], "AVOID")
        self.assertEqual(result["queue_action"], "SKIP")
        self.assertTrue(result["hard_financial_risk"])

    def test_prioritization_soft_avoid_insufficient_is_wait(self):
        action, _ = classify_composite_priority({
            "score": 20,
            "coverage_pct": 40,
            "confidence_pct": 35,
            "financial_health_score": 60,
            "valuation_score": 20,
            "quality_score": 20,
        })
        self.assertEqual(action, "WAIT")

    def test_prioritization_hard_financial_risk_is_avoid(self):
        action, _ = classify_composite_priority({
            "score": 20,
            "coverage_pct": 40,
            "confidence_pct": 35,
            "financial_health_score": 20,
            "valuation_score": 20,
            "quality_score": 20,
        })
        self.assertEqual(action, "AVOID")

    def test_downstream_existing_avoid_is_still_preserved(self):
        payload = {
            "items": [{
                "market": "USA",
                "ticker": "A",
                "priority_action": "AVOID",
                "score": 20,
                "coverage_pct": 20,
                "confidence_pct": 20,
                "data_quality_status": "INSUFFICIENT",
                "data_quality_label": "NIEWYSTARCZAJĄCE",
                "data_quality_reason": "Za mało danych.",
                "decision_ready": False,
                "priority_reason": "test",
            }],
            "count": 1,
            "universe_count": 1,
            "error_count": 0,
        }
        result = build_composite_action_queue(payload, include_avoid=True)
        item = result["items"][0]
        self.assertEqual(item["priority_action"], "AVOID")
        self.assertEqual(item["queue_action"], "SKIP")


if __name__ == "__main__":
    unittest.main()
