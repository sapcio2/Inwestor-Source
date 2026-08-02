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

    def watchlist_items(
        self,
        *,
        enabled_only=True,
    ):
        return []

    def watchlist_item(
        self,
        *,
        market,
        ticker,
    ):
        return None

    def watchlist_filters(self):
        return {
            "markets": [],
            "groups": [],
            "sectors": [],
            "indexes": [],
        }

    def watchlist_opportunities(
        self,
        *,
        limit=10,
    ):
        return []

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

        paths = app.openapi()["paths"]

        for path in (
            "/health",
            "/api/v1/portfolio",
            "/api/v1/watchlist",
            "/api/v1/watchlist/filters",
            "/api/v1/watchlist/opportunities",
            "/api/v1/watchlist/{market}/{ticker}",
        ):
            self.assertIn(
                path,
                paths,
            )


if __name__ == "__main__":
    unittest.main()
