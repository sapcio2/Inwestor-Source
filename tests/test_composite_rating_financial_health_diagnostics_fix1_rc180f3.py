import unittest

from app.backend.composite_rating_service import _build_component_diagnostics


class CompositeRatingFinancialHealthDiagnosticsFix1RC180f3Tests(unittest.TestCase):
    def test_missing_financial_health_action_keeps_import_instruction(self):
        result = _build_component_diagnostics(
            valuation={"score": 70},
            financial_health={"score": None, "rating": "INCOMPLETE"},
            growth={"score": 60},
            piotroski={"score": 4},
            altman=None,
            beneish=None,
            ratios={"quality_score": 50},
            errors=[],
        )
        item = next(x for x in result if x["component"] == "FINANCIAL_HEALTH")
        self.assertFalse(item["available"])
        self.assertIn("Zaimportuj", item["action"])
        self.assertIn("częściowy Piotroski", item["action"])


if __name__ == "__main__":
    unittest.main()
