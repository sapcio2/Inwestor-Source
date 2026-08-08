import unittest

from app.backend.schemas import CompositeRatingResponse


class CompositeRatingFix3bSchemaRC180eTests(unittest.TestCase):
    def test_schema_accepts_diagnostics(self):
        value = CompositeRatingResponse.model_validate({
            "market":"GPW","ticker":"PZU","score":76.9,"rating":"BUY",
            "coverage_pct":30.0,"confidence_pct":76.0,"complete":False,
            "available_components":1,"total_components":4,
            "components":[],
            "weights":{"VALUATION":0.3,"FINANCIAL_HEALTH":0.3,"GROWTH":0.2,"QUALITY":0.2},
            "errors":[],
            "diagnostics":[{
                "component":"GROWTH",
                "status":"MISSING",
                "available":False,
                "message":"Brak historii.",
                "action":"Zaimportuj dane.",
                "source":"FINANCIAL_GROWTH",
            }],
            "engine_status":{"valuation":True,"financial_health":False,"growth":False,
                             "piotroski":False,"altman":False,"beneish":False,"ratios":False},
        })
        self.assertEqual(value.diagnostics[0].component, "GROWTH")
        self.assertEqual(value.diagnostics[0].status, "MISSING")


if __name__ == "__main__":
    unittest.main()
