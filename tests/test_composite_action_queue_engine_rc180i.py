import unittest
from app.backend.composite_action_queue import build_composite_action_queue

class T(unittest.TestCase):
    def test_queue_translation_and_order(self):
        payload={"items":[
            {"market":"GPW","ticker":"W","priority_action":"WATCH","score":60,"coverage_pct":100,"confidence_pct":70,"priority_reason":"watch"},
            {"market":"GPW","ticker":"T","priority_action":"TOP_PICK","score":80,"coverage_pct":100,"confidence_pct":80,"priority_reason":"top"},
            {"market":"GPW","ticker":"A","priority_action":"AVOID","score":30,"coverage_pct":100,"confidence_pct":80,"priority_reason":"avoid"},
            {"market":"GPW","ticker":"M","priority_action":"WAIT","score":50,"coverage_pct":100,"confidence_pct":70,"priority_reason":"wait"},
        ],"count":4,"universe_count":4,"error_count":0}
        result=build_composite_action_queue(payload,limit=10)
        self.assertEqual([x["ticker"] for x in result["items"]],["T","W","M"])
        self.assertEqual([x["queue_action"] for x in result["items"]],["ANALYZE_NOW","REVIEW","MONITOR"])
        self.assertFalse(result["automatic_trading"])
    def test_include_avoid_maps_to_skip(self):
        payload={"items":[{"market":"GPW","ticker":"A","priority_action":"AVOID","priority_reason":"x"}],"count":1}
        result=build_composite_action_queue(payload,include_avoid=True)
        self.assertEqual(result["items"][0]["queue_action"],"SKIP")
