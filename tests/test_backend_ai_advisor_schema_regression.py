from __future__ import annotations

import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.backend.schemas import (
    AIAdvisorRecommendationResponse,
    AIAdvisorResponse,
)


RECOMMENDATION = {
    "priority": 45,
    "category": "MARKET",
    "title": "Otoczenie rynku sprzyja zakupom",
    "summary": "Rynek jest korzystny.",
    "reason": "Faza rynku: BULLISH.",
    "action": "Realizuj najlepsze gotowe plany.",
    "expected_impact": 2,
    "affected_ticker": "",
    "confidence": 90,
    "blocking_issue": "",
    "source_code": "MARKET_FAVORABLE",
}


class FakeAPI:
    def dashboard_snapshot(self, *, force_refresh=False, **kwargs):
        return {
            "generated_at": "2026-08-04T16:00:00+00:00",
            "portfolio_health": None,
            "ai_advisor": {
                "headline": "Rynek sprzyja selektywnym zakupom",
                "summary": "Test raportu AI Advisor.",
                "primary": RECOMMENDATION,
                "opportunity": None,
                "risk": None,
                "recommendations": [RECOMMENDATION],
            },
        }

    def close(self):
        return None


class AIAdvisorSchemaRegressionTests(unittest.TestCase):
    def test_schema_classes_are_importable(self):
        self.assertEqual(
            AIAdvisorResponse.__name__,
            "AIAdvisorResponse",
        )
        self.assertEqual(
            AIAdvisorRecommendationResponse.__name__,
            "AIAdvisorRecommendationResponse",
        )

    def test_market_recommendation_is_valid(self):
        item = AIAdvisorRecommendationResponse.model_validate(
            RECOMMENDATION
        )

        self.assertEqual(item.category, "MARKET")
        self.assertEqual(item.source_code, "MARKET_FAVORABLE")

    def test_response_contract_is_strict(self):
        payload = {
            "generated_at": "2026-08-04T16:00:00+00:00",
            "headline": "Test",
            "summary": "Test",
            "primary_decision": RECOMMENDATION,
            "best_opportunity": None,
            "largest_risk": None,
            "recommendations": [RECOMMENDATION],
            "portfolio_health": None,
            "unexpected": True,
        }

        with self.assertRaises(ValidationError):
            AIAdvisorResponse.model_validate(payload)

    def test_backend_application_starts_with_ai_advisor_route(self):
        app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

        with TestClient(app) as client:
            response = client.get("/api/v1/ai-advisor")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(
            data["primary_decision"]["source_code"],
            "MARKET_FAVORABLE",
        )
        self.assertEqual(
            data["recommendations"][0]["category"],
            "MARKET",
        )


if __name__ == "__main__":
    unittest.main()
