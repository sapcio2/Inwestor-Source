import unittest
from app.backend.composite_action_queue import build_composite_action_queue
from app.backend.composite_decision_details import build_composite_decision_details

class DecisionCenterDataQualityGuardTests(unittest.TestCase):
    def test_insufficient_forces_monitor(self):
        payload={"items":[{"market":"USA","ticker":"LOWDATA","priority_action":"TOP_PICK","score":88,
            "coverage_pct":40,"confidence_pct":35,"data_quality_status":"INSUFFICIENT",
            "data_quality_label":"NIEWYSTARCZAJĄCE","data_quality_reason":"Za mało danych.",
            "decision_ready":False,"priority_reason":"test"}],
            "count":1,"universe_count":1,"error_count":0}
        item=build_composite_action_queue(payload)["items"][0]
        self.assertEqual(item["queue_action"],"MONITOR")
        self.assertFalse(item["decision_ready"])

    def test_low_cannot_analyze_now(self):
        payload={"items":[{"market":"USA","ticker":"LOW","priority_action":"TOP_PICK","score":80,
            "coverage_pct":70,"confidence_pct":50,"data_quality_status":"LOW",
            "data_quality_label":"NISKA","data_quality_reason":"Wynik wstępny.",
            "decision_ready":False,"priority_reason":"test"}],
            "count":1,"universe_count":1,"error_count":0}
        item=build_composite_action_queue(payload)["items"][0]
        self.assertEqual(item["queue_action"],"REVIEW")

    def test_details_insufficient_forces_wait_monitor(self):
        composite={"market":"USA","ticker":"LOWDATA","score":90,"rating":"STRONG_BUY",
            "coverage_pct":40,"confidence_pct":35,"available_components":2,"total_components":4,
            "components":[],"diagnostics":[]}
        result=build_composite_decision_details(composite,priority_action="TOP_PICK",
            priority_reason="test",queue_action="ANALYZE_NOW")
        self.assertEqual(result["priority_action"],"WAIT")
        self.assertEqual(result["queue_action"],"MONITOR")
        self.assertEqual(result["data_quality_status"],"INSUFFICIENT")
        self.assertFalse(result["decision_ready"])
        self.assertTrue(result["follow_up"])

    def test_high_quality_preserves_action(self):
        composite={"market":"USA","ticker":"GOOD","score":80,"rating":"BUY",
            "coverage_pct":100,"confidence_pct":80,"available_components":4,"total_components":4,
            "components":[],"diagnostics":[]}
        result=build_composite_decision_details(composite,priority_action="TOP_PICK",
            priority_reason="test",queue_action="ANALYZE_NOW")
        self.assertEqual(result["priority_action"],"TOP_PICK")
        self.assertEqual(result["queue_action"],"ANALYZE_NOW")
        self.assertEqual(result["data_quality_status"],"HIGH")
        self.assertTrue(result["decision_ready"])
