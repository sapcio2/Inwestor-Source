
from __future__ import annotations
import unittest
from app.backend.application import create_app
from app.backend.config import BackendSettings

class FakeAPI:
    def close(self):
        pass

class HA6bOpenAPIContractTests(unittest.TestCase):
    def setUp(self):
        self.schema = create_app(
            settings=BackendSettings(),
            api_factory=FakeAPI,
            initialize_runtime=False,
        ).openapi()

    def test_health_is_documented_readonly_get(self):
        operation = self.schema["paths"]["/api/v1/home-assistant/health"]["get"]
        self.assertEqual(operation["operationId"], "home_assistant.health")
        self.assertEqual(operation["tags"], ["Home Assistant"])
        self.assertTrue(operation["summary"])
        self.assertTrue(operation["description"])

    def test_namespace_includes_positions_and_only_get_endpoints(self):
        paths = {
            p: m
            for p, m in self.schema["paths"].items()
            if p.startswith("/api/v1/home-assistant")
        }
        self.assertEqual(
            set(paths),
            {
                "/api/v1/home-assistant/status",
                "/api/v1/home-assistant/portfolio",
                "/api/v1/home-assistant/sensors",
                "/api/v1/home-assistant/health",
                "/api/v1/home-assistant/freshness",
                "/api/v1/home-assistant/positions",
            "/api/v1/home-assistant/history/{ticker}",
                "/api/v1/home-assistant/watchlist",
                "/api/v1/home-assistant/report-notifications",
                "/api/v1/home-assistant/recent-reports",
                "/api/v1/home-assistant/upcoming-reports",
                '/api/v1/home-assistant/dividend-calendar',
            '/api/v1/home-assistant/dividend-events',
                "/api/v1/home-assistant/entities",
                "/api/v1/home-assistant/buy-signals",
            '/api/v1/home-assistant/buy-signal-events',
            '/api/v1/home-assistant/report-events',
            '/api/v1/home-assistant/system-alerts',
                '/api/v1/home-assistant/system-alert-events',
            },
        )
        for path, methods in paths.items():
            visible = {m for m in methods if not m.startswith("x-")}
            self.assertEqual(visible, {"get"}, path)


if __name__ == "__main__":
    unittest.main()
