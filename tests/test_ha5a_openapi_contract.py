from __future__ import annotations

import unittest

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        return None


class HA5aOpenAPIContractTests(unittest.TestCase):
    def setUp(self):
        self.schema = create_app(
            settings=BackendSettings(),
            api_factory=FakeAPI,
            initialize_runtime=False,
        ).openapi()

    def test_namespace_contains_status_only(self):
        paths = {
            path: methods
            for path, methods in self.schema["paths"].items()
            if path.startswith("/api/v1/home-assistant")
        }
        self.assertEqual(
            set(paths),
            {"/api/v1/home-assistant/status"},
        )
        self.assertEqual(
            {method for method in paths["/api/v1/home-assistant/status"] if not method.startswith("x-")},
            {"get"},
        )

    def test_namespace_has_no_write_methods(self):
        for path, methods in self.schema["paths"].items():
            if not path.startswith("/api/v1/home-assistant"):
                continue
            for method in ("post", "put", "patch", "delete"):
                self.assertNotIn(method, methods)

    def test_private_portfolio_is_not_exposed_by_ha5a(self):
        self.assertNotIn("/api/v1/home-assistant/portfolio", self.schema["paths"])
        operation = self.schema["paths"]["/api/v1/home-assistant/status"]["get"]
        self.assertEqual(operation["operationId"], "home_assistant.status")
        self.assertEqual(operation["tags"], ["Home Assistant"])
        self.assertTrue(operation["summary"])
        self.assertTrue(operation["description"])


if __name__ == "__main__":
    unittest.main()
