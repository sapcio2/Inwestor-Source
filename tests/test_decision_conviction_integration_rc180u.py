import unittest
from app.backend.composite_decision_details import build_composite_decision_details

def composite(score=80,coverage=100,confidence=85,health=78):
    return {
        "market":"GPW","ticker":"TEST","score":score,"rating":"BUY",
        "coverage_pct":coverage,"confidence_pct":confidence,
        "available_components":4,"total_components":4,
        "components":[
            {"name":"VALUATION","normalized_score":85,"confidence_pct":80,"available":True},
            {"name":"FINANCIAL_HEALTH","normalized_score":health,"confidence_pct":80,"available":True},
            {"name":"GROWTH","normalized_score":82,"confidence_pct":80,"available":True},
            {"name":"QUALITY","normalized_score":80,"confidence_pct":80,"available":True},
        ],
        "diagnostics":[],
        "valuation_context":{"current_price":100,"fair_value":135,"confidence_pct":80,"source":"FAIR_VALUE_PROPOSAL"},
    }

class DecisionConvictionIntegrationRC180UTests(unittest.TestCase):
    def test_exposes_conviction(self):
        r=build_composite_decision_details(composite(),priority_action="TOP_PICK",priority_reason="Test",queue_action="ANALYZE_NOW")
        self.assertIn("conviction_score",r)
        self.assertGreater(r["conviction_score"],0)

    def test_data_quality_guard_wins(self):
        r=build_composite_decision_details(composite(coverage=40,confidence=35),priority_action="TOP_PICK",priority_reason="Test",queue_action="ANALYZE_NOW")
        self.assertEqual((r["priority_action"],r["queue_action"]),("WAIT","MONITOR"))
        self.assertLessEqual(r["conviction_score"],30)

    def test_hard_risk_wins(self):
        r=build_composite_decision_details(composite(health=20),priority_action="TOP_PICK",priority_reason="Test",queue_action="ANALYZE_NOW")
        self.assertEqual((r["priority_action"],r["queue_action"]),("AVOID","SKIP"))
        self.assertLessEqual(r["conviction_score"],20)

    def test_fair_value_unchanged(self):
        r=build_composite_decision_details(composite(),priority_action="TOP_PICK",priority_reason="Test",queue_action="ANALYZE_NOW")
        self.assertEqual(r["fair_value"],135.0)
        self.assertEqual(r["valuation_potential_pct"],35.0)

if __name__=="__main__":
    unittest.main()
