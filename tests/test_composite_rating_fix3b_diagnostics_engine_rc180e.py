import unittest

from app.backend.composite_rating_service import _build_component_diagnostics


class CompositeRatingFix3bDiagnosticsEngineRC180eTests(unittest.TestCase):
    def test_missing_components_get_actionable_diagnostics(self):
        result = _build_component_diagnostics(
            valuation={"fair_value": 120},
            financial_health=None,
            growth=None,
            piotroski=None,
            altman=None,
            beneish=None,
            ratios=None,
            errors=[],
        )
        by_name = {item["component"]: item for item in result}

        self.assertTrue(by_name["VALUATION"]["available"])
        self.assertFalse(by_name["FINANCIAL_HEALTH"]["available"])
        self.assertFalse(by_name["GROWTH"]["available"])
        self.assertFalse(by_name["QUALITY"]["available"])
        self.assertIn("Zaimportuj", by_name["FINANCIAL_HEALTH"]["action"])
        self.assertIn("roczne", by_name["GROWTH"]["action"])
        self.assertIn("Piotroski", by_name["QUALITY"]["action"])

    def test_engine_error_is_reported_as_error_status(self):
        result = _build_component_diagnostics(
            valuation=None,
            financial_health=None,
            growth=None,
            piotroski=None,
            altman=None,
            beneish=None,
            ratios=None,
            errors=[{"component": "GROWTH", "error": "boom"}],
        )
        by_name = {item["component"]: item for item in result}
        self.assertEqual(by_name["GROWTH"]["status"], "ERROR")
        self.assertIn("boom", by_name["GROWTH"]["message"])


if __name__ == "__main__":
    unittest.main()
