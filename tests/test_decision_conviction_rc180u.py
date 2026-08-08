import unittest
from app.backend.decision_conviction import calculate_decision_conviction

def base_composite(score=80, coverage=100, confidence=85, components=None):
    if components is None:
        components=[
            {"name":"VALUATION","normalized_score":85,"available":True},
            {"name":"FINANCIAL_HEALTH","normalized_score":78,"available":True},
            {"name":"GROWTH","normalized_score":82,"available":True},
            {"name":"QUALITY","normalized_score":80,"available":True},
        ]
    return {"score":score,"coverage_pct":coverage,"confidence_pct":confidence,"components":components}

class DecisionConvictionRC180UTests(unittest.TestCase):
    def test_strong_top_pick_can_be_very_high(self):
        r=calculate_decision_conviction(base_composite(),priority_action="TOP_PICK",queue_action="ANALYZE_NOW",data_quality_status="HIGH",decision_ready=True,valuation_potential_pct=35)
        self.assertGreaterEqual(r["conviction_score"],80)
        self.assertEqual(r["conviction_level"],"VERY_HIGH")

    def test_wait_is_capped(self):
        r=calculate_decision_conviction(base_composite(),priority_action="WAIT",queue_action="MONITOR",data_quality_status="HIGH",decision_ready=True,valuation_potential_pct=50)
        self.assertLessEqual(r["conviction_score"],45)

    def test_avoid_is_capped(self):
        r=calculate_decision_conviction(base_composite(),priority_action="AVOID",queue_action="SKIP",data_quality_status="HIGH",decision_ready=True,valuation_potential_pct=80)
        self.assertLessEqual(r["conviction_score"],25)

    def test_insufficient_caps_conviction(self):
        r=calculate_decision_conviction(base_composite(),priority_action="TOP_PICK",queue_action="ANALYZE_NOW",data_quality_status="INSUFFICIENT",decision_ready=False,valuation_potential_pct=40)
        self.assertLessEqual(r["conviction_score"],30)
        self.assertIn("jakość danych",r["conviction_limiting_factors"])

    def test_hard_financial_risk_caps_at_20(self):
        r=calculate_decision_conviction(base_composite(),priority_action="AVOID",queue_action="SKIP",data_quality_status="MEDIUM",decision_ready=True,valuation_potential_pct=60,hard_financial_risk=True)
        self.assertLessEqual(r["conviction_score"],20)

    def test_disagreement_lowers_agreement(self):
        r=calculate_decision_conviction(base_composite(components=[
            {"name":"VALUATION","normalized_score":95,"available":True},
            {"name":"FINANCIAL_HEALTH","normalized_score":40,"available":True},
            {"name":"GROWTH","normalized_score":80,"available":True},
            {"name":"QUALITY","normalized_score":50,"available":True},
        ]),priority_action="WATCH",queue_action="REVIEW",data_quality_status="HIGH",decision_ready=True,valuation_potential_pct=30)
        self.assertLess(r["conviction_agreement_pct"],55)

if __name__=="__main__":
    unittest.main()
