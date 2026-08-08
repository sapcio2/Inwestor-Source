import unittest
from app.backend.schemas import CompositeRatingResponse

class CompositeRatingRestSchemaRC180dTests(unittest.TestCase):
    def test_schema_accepts_service_contract(self):
        value = CompositeRatingResponse.model_validate({
            "market":"GPW","ticker":"PZU","score":78.0,"rating":"BUY",
            "coverage_pct":100.0,"confidence_pct":91.0,"complete":True,
            "available_components":4,"total_components":4,
            "components":[{
                "name":"VALUATION","available":True,"raw_score":80.0,
                "normalized_score":80.0,"configured_weight":0.3,
                "effective_weight":0.3,"weighted_contribution":24.0,
                "confidence_pct":90.0,"source":"DCF","explanation":"OK"
            }],
            "weights":{"VALUATION":0.3,"FINANCIAL_HEALTH":0.3,"GROWTH":0.2,"QUALITY":0.2},
            "errors":[],
            "engine_status":{"valuation":True,"financial_health":True,"growth":True,
                             "piotroski":True,"altman":True,"beneish":True,"ratios":True},
        })
        self.assertEqual(value.rating, "BUY")
        self.assertEqual(value.components[0].name, "VALUATION")

if __name__ == "__main__":
    unittest.main()
