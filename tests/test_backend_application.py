import unittest

from app.backend.application import create_app
from app.backend.config import BackendSettings


class _FakeAPI:
    def health(self):
        return {
            "database": "OK",
            "schema_version": 405,
            "plugins": 3,
        }

    def portfolio_summary(self):
        return {
            "position_count": 0,
            "value_pln": 0.0,
            "gain_pln": 0.0,
            "positions": [],
        }

    def close(self):
        return None


class BackendApplicationTests(
    unittest.TestCase
):
    def test_factory_creates_fastapi_app(self):
        app = create_app(
            settings=BackendSettings(),
            api_factory=_FakeAPI,
            initialize_runtime=False,
        )

        self.assertEqual(
            app.title,
            "Inwestor 5.0 API",
        )
        self.assertEqual(
            app.version,
            "5.0 RC0.1",
        )

    def test_routes_are_registered(self):
        app = create_app(
            settings=BackendSettings(),
            api_factory=_FakeAPI,
            initialize_runtime=False,
        )

        openapi_paths = app.openapi()["paths"]

        self.assertIn(
            "/health",
            openapi_paths,
        )
        self.assertIn(
            "/api/v1/portfolio",
            openapi_paths,
        )

        route_paths = {
            getattr(route, "path", "")
            for route in app.routes
        }

        self.assertIn(
            "/docs",
            route_paths,
        )
        self.assertIn(
            "/openapi.json",
            route_paths,
        )


if __name__ == "__main__":
    unittest.main()
