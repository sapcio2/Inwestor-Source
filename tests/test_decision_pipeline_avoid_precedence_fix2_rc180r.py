import unittest

from app.backend.decision_pipeline_guard import apply_decision_pipeline_guard
from app.backend.composite_action_queue import build_composite_action_queue


class AvoidPrecedenceFix2Tests(unittest.TestCase):
    def test_avoid_with_insufficient_data_stays_avoid_skip(self):
        result = apply_decision_pipeline_guard(
            {
                "coverage_pct": 20,
                "confidence_pct": 20,
            },
            priority_action="AVOID",
            queue_action="SKIP",
            explicit_data_quality=True,
        )
        self.assertEqual(result["priority_action"], "AVOID")
        self.assertEqual(result["queue_action"], "SKIP")

    def test_avoid_with_low_data_stays_avoid_skip(self):
        result = apply_decision_pipeline_guard(
            {
                "coverage_pct": 70,
                "confidence_pct": 50,
            },
            priority_action="AVOID",
            queue_action="SKIP",
            explicit_data_quality=True,
        )
        self.assertEqual(result["priority_action"], "AVOID")
        self.assertEqual(result["queue_action"], "SKIP")

    def test_action_queue_filters_avoid_when_not_included(self):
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
        result = build_composite_action_queue(payload, include_avoid=False)
        self.assertEqual(result["items"], [])

    def test_action_queue_keeps_skip_when_avoid_included(self):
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
        self.assertEqual(result["items"][0]["priority_action"], "AVOID")
        self.assertEqual(result["items"][0]["queue_action"], "SKIP")


if __name__ == "__main__":
    unittest.main()
