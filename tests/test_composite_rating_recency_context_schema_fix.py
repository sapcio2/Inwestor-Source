import unittest
from app.backend.schemas import CompositeRatingResponse


class CompositeRatingRecencyContextSchemaFixTests(unittest.TestCase):
    def _payload(self):
        return {
            "market": "GPW",
            "ticker": "PZU",
            "score": 78.0,
            "rating": "BUY",
            "coverage_pct": 100.0,
            "confidence_pct": 91.0,
            "complete": True,
            "available_components": 4,
            "total_components": 4,
            "components": [{
                "name": "VALUATION",
                "available": True,
                "raw_score": 80.0,
                "normalized_score": 80.0,
                "configured_weight": 0.3,
                "effective_weight": 0.3,
                "weighted_contribution": 24.0,
                "confidence_pct": 90.0,
                "source": "DCF",
                "explanation": "OK",
            }],
            "weights": {
                "VALUATION": 0.3,
                "FINANCIAL_HEALTH": 0.3,
                "GROWTH": 0.2,
                "QUALITY": 0.2,
            },
            "errors": [],
            "diagnostics": [],
            "engine_status": {
                "valuation": True,
                "financial_health": True,
                "growth": True,
                "piotroski": True,
                "altman": True,
                "beneish": True,
                "ratios": True,
            },
            "recency_context": {
                "quote_time": "2026-08-10T15:57:58+00:00",
                "fundamentals_updated_at": "2026-08-08T10:00:00+00:00",
                "fair_value_created_at": "2026-08-09T12:00:00+00:00",
            },
        }

    def test_schema_accepts_service_recency_context(self):
        value = CompositeRatingResponse.model_validate(self._payload())
        self.assertIsNotNone(value.recency_context)
        self.assertEqual(value.recency_context.quote_time, "2026-08-10T15:57:58+00:00")
        self.assertEqual(value.recency_context.fundamentals_updated_at, "2026-08-08T10:00:00+00:00")
        self.assertEqual(value.recency_context.fair_value_created_at, "2026-08-09T12:00:00+00:00")

    def test_recency_context_defaults_are_safe(self):
        payload = self._payload()
        payload["recency_context"] = {}
        value = CompositeRatingResponse.model_validate(payload)
        self.assertEqual(value.recency_context.quote_time, "")
        self.assertEqual(value.recency_context.fundamentals_updated_at, "")
        self.assertEqual(value.recency_context.fair_value_created_at, "")

    def test_recency_context_remains_strict(self):
        payload = self._payload()
        payload["recency_context"]["unexpected"] = "x"
        with self.assertRaises(Exception):
            CompositeRatingResponse.model_validate(payload)


if __name__ == "__main__":
    unittest.main()
