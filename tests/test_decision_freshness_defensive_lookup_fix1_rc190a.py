import unittest
from unittest.mock import patch

from app.backend.composite_rating_service import composite_rating_service


class DecisionFreshnessDefensiveLookupFix1RC190ATests(unittest.TestCase):
    def _service_with_legacy_connection(self, connection):
        with patch("app.backend.composite_rating_service._latest_fair_value",
                   return_value={"fair_value": 120, "market_price": 100, "confidence_pct": 90}), \
             patch("app.backend.composite_rating_service.financial_health_score",
                   return_value={"score": 80, "confidence_pct": 100}), \
             patch("app.backend.composite_rating_service._growth_payload",
                   return_value={"growth_score": 70, "coverage_pct": 100}), \
             patch("app.backend.composite_rating_service.piotroski_f_score",
                   return_value={"score": 8, "complete": True}), \
             patch("app.backend.composite_rating_service.altman_z_score",
                   return_value={"zone": "SAFE", "complete": True}), \
             patch("app.backend.composite_rating_service.beneish_m_score",
                   return_value={"risk": "LOW", "complete": True}), \
             patch("app.backend.composite_rating_service._quality_ratio_payload",
                   return_value={"quality_score": 75, "coverage_pct": 100}):
            return composite_rating_service(connection, market="GPW", ticker="PZU")

    def test_plain_object_connection_does_not_abort_decision(self):
        result = self._service_with_legacy_connection(object())
        self.assertEqual(result["recency_context"], {
            "quote_time": "",
            "fundamentals_updated_at": "",
            "fair_value_created_at": "",
        })
        self.assertIsNotNone(result["score"])

    def test_sqlite_lookup_error_degrades_to_missing_timestamp(self):
        class BrokenConnection:
            def execute(self, *_args, **_kwargs):
                import sqlite3
                raise sqlite3.DatabaseError("unavailable")

        result = self._service_with_legacy_connection(BrokenConnection())
        self.assertEqual(result["recency_context"]["quote_time"], "")
        self.assertEqual(result["recency_context"]["fundamentals_updated_at"], "")
        self.assertEqual(result["recency_context"]["fair_value_created_at"], "")


if __name__ == "__main__":
    unittest.main()
