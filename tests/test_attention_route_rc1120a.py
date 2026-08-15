from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

class FakeAPI:
    def dashboard_snapshot(self, force_refresh=False, user_id=None):
        return {
            "ranking": {},
            "portfolio_score": 70,
            "recommendation": {},
            "items": [],
            "portfolio_health": None,
        }

    def composite_rating_action_queue(self, *, market="", limit=15, min_coverage_pct=75.0, include_avoid=False):
        return {
            "items": [],
            "count": 0,
            "source_count": 0,
            "source_universe_count": 0,
            "error_count": 0,
            "counts": {"ANALYZE_NOW": 0, "REVIEW": 0, "MONITOR": 0, "SKIP": 0},
            "limit": limit,
            "include_avoid": include_avoid,
            "automatic_trading": False,
        }

    def close(self):
        pass

class AttentionRouteRC1120aTests(unittest.TestCase):
    def test_attention_endpoint_contract(self):
        app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            response = client.get("/api/v1/decision-center/attention")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "OK")
        self.assertFalse(payload["automatic_trading"])

    def test_openapi_contains_attention(self):
        app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )
        schema = app.openapi()
        self.assertIn("/api/v1/decision-center/attention", schema["paths"])
        self.assertIn("AttentionBriefResponse", schema["components"]["schemas"])

if __name__ == "__main__":
    unittest.main()
