import unittest

from app.backend.application import create_app
from app.backend.config import BackendSettings


class _FakeAPI:
    def close(self):
        return None


class BackendOpenApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(),
            api_factory=_FakeAPI,
            initialize_runtime=False,
        )
        self.schema = self.app.openapi()

    def test_info_metadata(self):
        info = self.schema["info"]
        self.assertEqual(info["title"], "Inwestor 5.0 API")
        self.assertEqual(info["version"], "5.0 RC0.6")
        self.assertIn("Backend webowy", info["description"])
        self.assertIn("contact", info)
        self.assertIn("license", info)

    def test_tags_and_servers(self):
        self.assertEqual(
            {tag["name"] for tag in self.schema["tags"]},
            {
                "System",
                "Authentication",
                "Users",
                "Portfolio",
                "Watchlist",
                "Dashboard",
                "Orders",
                "Transactions",
                "AI Decision Center",
                "Imports",
                "Market Data",
            "Market Intelligence",
                "Fair Value",
            "Scanner",
            },
        )
        self.assertEqual(
            self.schema["servers"][0]["url"],
            "http://127.0.0.1:8000",
        )

    def test_operation_ids_are_unique(self):
        operation_ids = [
            operation["operationId"]
            for methods in self.schema["paths"].values()
            for method, operation in methods.items()
            if not method.startswith("x-")
        ]
        self.assertEqual(len(operation_ids), len(set(operation_ids)))
        for expected in (
            "system.health",
            "portfolio.summary",
            "watchlist.list",
            "dashboard.snapshot",
            "orders.create",
            "transactions.list",
            "decision_center.list",
            "decision_center.item",
            "imports.xtb.preview",
            "imports.xtb.create",
            "market_data.status",
            "market_data.refresh",
        ):
            self.assertIn(expected, operation_ids)

    def test_all_public_operations_have_docs(self):
        for path, methods in self.schema["paths"].items():
            for method, operation in methods.items():
                if method.startswith("x-"):
                    continue
                with self.subTest(path=path, method=method):
                    self.assertTrue(operation.get("summary"))
                    self.assertTrue(operation.get("description"))
                    self.assertTrue(operation.get("tags"))

    def test_health_alias_is_hidden(self):
        self.assertIn("/api/v1/health", self.schema["paths"])
        self.assertNotIn("/health", self.schema["paths"])


if __name__ == "__main__":
    unittest.main()
