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

    def test_namespace_contains_status_and_readonly_extensions(self):
        paths = {
            path: methods
            for path, methods in self.schema["paths"].items()
            if path.startswith("/api/v1/home-assistant")
        }

        self.assertIn("/api/v1/home-assistant/status", paths)
        self.assertIn("/api/v1/home-assistant/portfolio", paths)

        for path, methods in paths.items():
            visible_methods = {
                method
                for method in methods
                if not method.startswith("x-")
            }
            self.assertEqual(
                visible_methods,
                {"get"},
                f"{path} must remain read-only",
            )

    def test_namespace_has_no_write_methods(self):
        for path, methods in self.schema["paths"].items():
            if not path.startswith("/api/v1/home-assistant"):
                continue
            for method in ("post", "put", "patch", "delete"):
                self.assertNotIn(method, methods)

    def test_status_contract_remains_stable(self):
        operation = self.schema["paths"]["/api/v1/home-assistant/status"]["get"]
        self.assertEqual(operation["operationId"], "home_assistant.status")
        self.assertEqual(operation["tags"], ["Home Assistant"])
        self.assertTrue(operation["summary"])
        self.assertTrue(operation["description"])

    def test_portfolio_extension_is_documented_readonly_get(self):
        operation = self.schema["paths"]["/api/v1/home-assistant/portfolio"]["get"]
        self.assertEqual(operation["operationId"], "home_assistant.portfolio")
        self.assertEqual(operation["tags"], ["Home Assistant"])
        self.assertTrue(operation["summary"])
        self.assertTrue(operation["description"])


if __name__ == "__main__":
    unittest.main()
