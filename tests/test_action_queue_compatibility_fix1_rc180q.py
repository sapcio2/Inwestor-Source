import unittest

from app.backend.composite_action_queue import build_composite_action_queue


class ActionQueueCompatibilityFix1Tests(unittest.TestCase):
    def test_avoid_remains_skip_when_included(self):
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
        self.assertEqual(result["items"][0]["queue_action"], "SKIP")

    def test_avoid_is_filtered_when_not_included(self):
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

    def test_insufficient_top_pick_still_downgrades_to_monitor(self):
        payload = {
            "items": [{
                "market": "USA",
                "ticker": "T",
                "priority_action": "TOP_PICK",
                "score": 90,
                "coverage_pct": 40,
                "confidence_pct": 35,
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

        item = build_composite_action_queue(payload)["items"][0]
        self.assertEqual(item["queue_action"], "MONITOR")

    def test_low_top_pick_still_downgrades_to_review(self):
        payload = {
            "items": [{
                "market": "USA",
                "ticker": "T",
                "priority_action": "TOP_PICK",
                "score": 80,
                "coverage_pct": 70,
                "confidence_pct": 50,
                "data_quality_status": "LOW",
                "data_quality_label": "NISKA",
                "data_quality_reason": "Wynik wstępny.",
                "decision_ready": False,
                "priority_reason": "test",
            }],
            "count": 1,
            "universe_count": 1,
            "error_count": 0,
        }

        item = build_composite_action_queue(payload)["items"][0]
        self.assertEqual(item["queue_action"], "REVIEW")


if __name__ == "__main__":
    unittest.main()
