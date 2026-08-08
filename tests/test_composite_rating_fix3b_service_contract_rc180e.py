import unittest
from unittest.mock import patch

from app.backend.composite_rating_service import composite_rating_service


class CompositeRatingFix3bServiceContractRC180eTests(unittest.TestCase):
    def test_service_returns_four_diagnostics(self):
        with patch("app.backend.composite_rating_service._latest_fair_value", return_value={"score": 80}), \
             patch("app.backend.composite_rating_service.financial_health_score", return_value=None), \
             patch("app.backend.composite_rating_service._growth_payload", return_value=None), \
             patch("app.backend.composite_rating_service.piotroski_f_score", return_value=None), \
             patch("app.backend.composite_rating_service.altman_z_score", return_value=None), \
             patch("app.backend.composite_rating_service.beneish_m_score", return_value=None), \
             patch("app.backend.composite_rating_service._quality_ratio_payload", return_value=None):
            result = composite_rating_service(object(), market="GPW", ticker="PZU")

        self.assertEqual(len(result["diagnostics"]), 4)
        self.assertEqual(
            {item["component"] for item in result["diagnostics"]},
            {"VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY"},
        )


if __name__ == "__main__":
    unittest.main()
