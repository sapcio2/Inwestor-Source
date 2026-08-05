import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class _FakeAPI:
    def market_data_status(self):
        return {
            "target_count": 3,
            "quote_count": 2,
            "fx_count": 2,
            "last_quote_time": "2026-08-05T21:00:00",
            "last_fx_time": "2026-08-05T21:00:00",
            "targets_by_market": [{"market": "GPW", "count": 3}],
        }

    def market_data_refresh(self, *, scope="ALL"):
        return {
            "scope": scope,
            "started_at": "2026-08-05T21:00:00",
            "finished_at": "2026-08-05T21:00:01",
            "duration_ms": 1000,
            "targets": 3,
            "updated": 2,
            "failed_count": 1,
            "failed": ["ABC → ABC.WA"],
            "manual_snapshots": 1,
        }

    def close(self):
        return None


class BackendMarketDataTests(unittest.TestCase):
    def setUp(self):
        app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=_FakeAPI,
            initialize_runtime=False,
        )
        self.client = TestClient(app)

    def test_status_and_refresh_contract(self):
        status = self.client.get("/api/v1/market-data/status")
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["target_count"], 3)

        result = self.client.post(
            "/api/v1/market-data/refresh",
            json={"scope": "GPW"},
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["scope"], "GPW")
        self.assertEqual(result.json()["failed_count"], 1)

    def test_invalid_scope_is_rejected(self):
        response = self.client.post(
            "/api/v1/market-data/refresh",
            json={"scope": "EUROPE"},
        )
        self.assertEqual(response.status_code, 422)

    def test_openapi_is_documented(self):
        schema = self.client.get("/openapi.json").json()
        for path, method in (
            ("/api/v1/market-data/status", "get"),
            ("/api/v1/market-data/refresh", "post"),
        ):
            operation = schema["paths"][path][method]
            self.assertTrue(operation["summary"])
            self.assertTrue(operation["description"])
            self.assertEqual(operation["tags"], ["Market Data"])
