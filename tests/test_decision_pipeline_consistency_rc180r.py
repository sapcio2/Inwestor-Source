import unittest
from app.backend.composite_rating_prioritization import classify_composite_priority
from app.backend.composite_action_queue import build_composite_action_queue
from app.backend.composite_decision_details import build_composite_decision_details

class DecisionPipelineConsistencyIntegrationTests(unittest.TestCase):
    def test_prioritization_insufficient_is_wait(self):
        action,_=classify_composite_priority({"score":20,"coverage_pct":40,"confidence_pct":35,
            "financial_health_score":60,"valuation_score":20,"quality_score":20})
        self.assertEqual(action,"WAIT")

    def test_prioritization_hard_health_is_avoid(self):
        action,_=classify_composite_priority({"score":20,"coverage_pct":40,"confidence_pct":35,
            "financial_health_score":20,"valuation_score":20,"quality_score":20})
        self.assertEqual(action,"AVOID")

    def test_action_queue_hard_risk_is_skip(self):
        payload={"items":[{"market":"USA","ticker":"RISK","priority_action":"AVOID","score":20,
            "coverage_pct":40,"confidence_pct":35,"financial_health_score":20,
            "data_quality_status":"INSUFFICIENT","data_quality_label":"NIEWYSTARCZAJĄCE",
            "data_quality_reason":"Za mało danych.","decision_ready":False,"priority_reason":"risk"}],
            "count":1,"universe_count":1,"error_count":0}
        item=build_composite_action_queue(payload,include_avoid=True)["items"][0]
        self.assertEqual((item["priority_action"],item["queue_action"]),("AVOID","SKIP"))

    def test_details_same_hard_risk_policy(self):
        composite={"market":"USA","ticker":"RISK","score":20,"rating":"SELL","coverage_pct":40,
            "confidence_pct":35,"available_components":2,"total_components":4,
            "components":[{"name":"FINANCIAL_HEALTH","normalized_score":20,"confidence_pct":35,"available":True}],
            "diagnostics":[]}
        r=build_composite_decision_details(composite,priority_action="AVOID",priority_reason="risk",queue_action="SKIP")
        self.assertEqual((r["priority_action"],r["queue_action"]),("AVOID","SKIP"))
