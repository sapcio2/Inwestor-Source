import unittest
from app.backend.composite_rating_service import _build_component_diagnostics

class CompositeRatingFinancialHealthDiagnosticsRC180f3Tests(unittest.TestCase):
    def test_health_object_without_score_is_not_available(self):
        result=_build_component_diagnostics(
            valuation={"score":70},
            financial_health={"score":None,"rating":"INCOMPLETE"},
            growth={"score":60},
            piotroski={"score":4},
            altman=None,
            beneish=None,
            ratios={"quality_score":50},
            errors=[],
        )
        item=next(x for x in result if x["component"]=="FINANCIAL_HEALTH")
        self.assertFalse(item["available"])
        self.assertIn("nie ma jeszcze użytecznego score",item["message"])

if __name__ == "__main__":
    unittest.main()
