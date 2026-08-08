import unittest
from unittest.mock import patch

from app.backend.composite_rating_service import composite_rating_service


class CompositeRatingServiceRC180cTests(unittest.TestCase):
    def test_service_combines_real_engine_layers(self):
        with patch("app.backend.composite_rating_service._latest_fair_value",
                   return_value={"fair_value":120,"market_price":100,"confidence_pct":90}), \
             patch("app.backend.composite_rating_service.financial_health_score",
                   return_value={"score":80,"confidence_pct":100}), \
             patch("app.backend.composite_rating_service._growth_payload",
                   return_value={"growth_score":70,"coverage_pct":100}), \
             patch("app.backend.composite_rating_service.piotroski_f_score",
                   return_value={"score":8,"complete":True}), \
             patch("app.backend.composite_rating_service.altman_z_score",
                   return_value={"zone":"SAFE","complete":True}), \
             patch("app.backend.composite_rating_service.beneish_m_score",
                   return_value={"risk":"LOW","complete":True}), \
             patch("app.backend.composite_rating_service._quality_ratio_payload",
                   return_value={"quality_score":75,"coverage_pct":100}):
            result = composite_rating_service(object(), market="gpw", ticker="pzu")

        self.assertEqual(result["market"], "GPW")
        self.assertEqual(result["ticker"], "PZU")
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertEqual(result["available_components"], 4)
        self.assertEqual(result["errors"], [])
        self.assertIsNotNone(result["score"])


if __name__ == "__main__":
    unittest.main()
