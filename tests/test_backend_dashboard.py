import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class _FakeDashboardAPI:
    closed_instances = 0
    force_refresh_values = []

    def dashboard_snapshot(self, *, force_refresh=False, user_id=None):
        type(self).force_refresh_values.append(force_refresh)
        return {
            "is_complete": True,
            "errors": [],
            "summary": {"total_value": 100000.0},
            "positions": [{"ticker": "PZU"}],
            "ranking": {"portfolio_score": 72},
            "purchase_plan": {"status": "READY"},
            "recommendation": {
                "level": "WAIT",
                "score": 68,
            },
            "decisions": [{"ticker": "PZU", "action": "HOLD"}],
            "events": [{"ticker": "PZU", "days": 3}],
            "status": {
                "status": "OK",
                "message": "W porządku",
                "items": [],
            },
        }

    def close(self):
        type(self).closed_instances += 1


class BackendDashboardTests(unittest.TestCase):
    def setUp(self):
        _FakeDashboardAPI.closed_instances = 0
        _FakeDashboardAPI.force_refresh_values = []
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=_FakeDashboardAPI,
            initialize_runtime=False,
        )

    def test_full_dashboard_contract(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/dashboard")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["is_complete"])
        self.assertEqual(
            data["recommendation"]["level"],
            "WAIT",
        )

    def test_force_refresh_is_forwarded(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/dashboard",
                params={"force_refresh": "true"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            _FakeDashboardAPI.force_refresh_values,
            [True],
        )

    def test_section_endpoints(self):
        paths = (
            "/api/v1/dashboard/status",
            "/api/v1/dashboard/recommendation",
            "/api/v1/dashboard/decisions",
            "/api/v1/dashboard/events",
            "/api/v1/dashboard/purchase-plan",
        )

        with TestClient(self.app) as client:
            responses = [client.get(path) for path in paths]

        for response in responses:
            self.assertEqual(response.status_code, 200)

        self.assertEqual(responses[2].json()["total"], 1)
        self.assertEqual(responses[3].json()["total"], 1)

    def test_api_resource_is_closed(self):
        with TestClient(self.app) as client:
            client.get("/api/v1/dashboard")

        self.assertEqual(
            _FakeDashboardAPI.closed_instances,
            1,
        )


if __name__ == "__main__":
    unittest.main()
