import unittest
from app.backend.composite_decision_details import build_composite_decision_details

class T(unittest.TestCase):
    def test_strengths_weaknesses_followup(self):
        composite={
            "market":"GPW","ticker":"PZU","score":57.1,"rating":"HOLD",
            "coverage_pct":100,"confidence_pct":72,
            "available_components":4,"total_components":4,
            "components":[
                {"name":"VALUATION","normalized_score":76.9,"confidence_pct":80,"available":True},
                {"name":"FINANCIAL_HEALTH","normalized_score":44.4,"confidence_pct":60,"available":True},
                {"name":"GROWTH","normalized_score":58.4,"confidence_pct":80,"available":True},
                {"name":"QUALITY","normalized_score":45.2,"confidence_pct":80,"available":True},
            ],
            "diagnostics":[],
        }
        r=build_composite_decision_details(
            composite,priority_action="WATCH",priority_reason="x",queue_action="REVIEW"
        )
        self.assertIn("Wycena: mocny filar",r["strengths"][0])
        self.assertTrue(any("confidence" in x.lower() for x in r["follow_up"]))
        self.assertFalse(r["automatic_trading"])
