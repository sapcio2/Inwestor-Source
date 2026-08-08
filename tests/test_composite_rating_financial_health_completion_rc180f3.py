import unittest
from unittest.mock import patch
from app.backend.composite_rating_service import _usable_financial_health, composite_rating_service

class CompositeRatingFinancialHealthCompletionRC180f3Tests(unittest.TestCase):
    def test_usable_health_requires_real_score(self):
        self.assertFalse(_usable_financial_health(None))
        self.assertFalse(_usable_financial_health({"score":None}))
        self.assertTrue(_usable_financial_health({"score":55.6}))

    def test_partial_health_score_becomes_fourth_component(self):
        with patch("app.backend.composite_rating_service._latest_fair_value", return_value={"score":76.9,"confidence_pct":76}), \
             patch("app.backend.composite_rating_service.financial_health_score", return_value={"score":55.6,"confidence_pct":55.0,"complete":False}), \
             patch("app.backend.composite_rating_service._growth_payload", return_value={"score":58.4,"confidence_pct":100}), \
             patch("app.backend.composite_rating_service.piotroski_f_score", return_value={"score":5,"complete":False}), \
             patch("app.backend.composite_rating_service.altman_z_score", return_value={"complete":False,"zone":"INCOMPLETE"}), \
             patch("app.backend.composite_rating_service.beneish_m_score", return_value={"complete":False,"risk":"INCOMPLETE"}), \
             patch("app.backend.composite_rating_service._quality_ratio_payload", return_value={"quality_score":45.2,"coverage_pct":50}):
            result = composite_rating_service(object(), market="GPW", ticker="PZU")

        self.assertEqual(result["available_components"],4)
        self.assertEqual(result["coverage_pct"],100.0)
        self.assertTrue(result["engine_status"]["financial_health"])
        diag={x["component"]:x for x in result["diagnostics"]}
        self.assertTrue(diag["FINANCIAL_HEALTH"]["available"])

if __name__ == "__main__":
    unittest.main()
