import unittest

from app.backend.composite_action_queue import build_composite_action_queue


class LegacyPayloadCompatibilityFix2Tests(unittest.TestCase):
    def test_legacy_payload_preserves_historical_queue_actions(self):
        payload = {
            "items": [
                {
                    "market": "USA",
                    "ticker": "T",
                    "priority_action": "TOP_PICK",
                    "score": 90,
                    "coverage_pct": 100,
                    "confidence_pct": 80,
                    "priority_reason": "top",
                },
                {
                    "market": "USA",
                    "ticker": "W",
                    "priority_action": "WATCH",
                    "score": 65,
                    "coverage_pct": 90,
                    "confidence_pct": 70,
                    "priority_reason": "watch",
                },
                {
                    "market": "USA",
                    "ticker": "M",
                    "priority_action": "WAIT",
                    "score": 50,
                    "coverage_pct": 80,
                    "confidence_pct": 60,
                    "priority_reason": "wait",
                },
                {
                    "market": "USA",
                    "ticker": "A",
                    "priority_action": "AVOID",
                    "score": 20,
                    "coverage_pct": 20,
                    "confidence_pct": 20,
                    "priority_reason": "avoid",
                },
            ],
            "count": 4,
            "universe_count": 4,
            "error_count": 0,
        }

        result = build_composite_action_queue(payload)
        self.assertEqual(
            [x["queue_action"] for x in result["items"]],
            ["ANALYZE_NOW", "REVIEW", "MONITOR"],
        )
        self.assertEqual(
            [x["ticker"] for x in result["items"]],
            ["T", "W", "M"],
        )

    def test_legacy_avoid_still_skip_when_included(self):
        payload = {
            "items": [{
                "market": "USA",
                "ticker": "A",
                "priority_action": "AVOID",
                "score": 20,
                "coverage_pct": 20,
                "confidence_pct": 20,
                "priority_reason": "avoid",
            }],
            "count": 1,
            "universe_count": 1,
            "error_count": 0,
        }
        result = build_composite_action_queue(payload, include_avoid=True)
        self.assertEqual(result["items"][0]["queue_action"], "SKIP")

    def test_new_payload_still_applies_insufficient_guard(self):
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
        self.assertFalse(item["decision_ready"])

    def test_new_payload_still_applies_low_guard(self):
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
