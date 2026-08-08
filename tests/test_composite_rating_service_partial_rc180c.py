import unittest
from unittest.mock import patch

from app.backend.composite_rating_service import composite_rating_service


class CompositeRatingServicePartialRC180cTests(unittest.TestCase):
    def test_single_engine_failure_does_not_abort_composite(self):
        with patch("app.backend.composite_rating_service._latest_fair_value",
                   return_value={"score":80}), \
             patch("app.backend.composite_rating_service.financial_health_score",
                   side_effect=ValueError("missing statements")), \
             patch("app.backend.composite_rating_service._growth_payload",
                   return_value=None), \
             patch("app.backend.composite_rating_service.piotroski_f_score",
                   return_value={"score":7,"complete":True}), \
             patch("app.backend.composite_rating_service.altman_z_score",
                   return_value=None), \
             patch("app.backend.composite_rating_service.beneish_m_score",
                   return_value=None), \
             patch("app.backend.composite_rating_service._quality_ratio_payload",
                   return_value=None):
            result = composite_rating_service(object(), market="GPW", ticker="AAA")

        self.assertIsNotNone(result["score"])
        self.assertFalse(result["complete"])
        self.assertEqual(result["available_components"], 2)
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(result["errors"][0]["component"], "FINANCIAL_HEALTH")


if __name__ == "__main__":
    unittest.main()
