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

    def portfolio_summary(self, *, user_id=None):
        return {
            "summary": {
                "position_count": 0,
                "value_pln": 0.0,
                "gain_pln": 0.0,
                "gain_pct": 0.0,
                "total_cash_pln": 0.0,
                "reserved_cash_pln": 0.0,
                "available_cash_pln": 0.0,
                "net_worth_pln": 0.0,
            },
            "cash": {
                "total": 0.0,
                "reserved": 0.0,
                "available": 0.0,
                "accounts": [],
            },
            "allocation": {
                "markets": [],
                "sectors": [],
                "currencies": [],
                "account_types": [],
            },
            "positions": [],
        }

    def watchlist_items(self, *, enabled_only=True):
        return []

    def watchlist_item(self, *, market, ticker):
        return None

    def watchlist_filters(self):
        return {
            "markets": [],
            "groups": [],
            "sectors": [],
            "indexes": [],
        }

    def watchlist_opportunities(self, *, limit=10):
        return []

    def dashboard_snapshot(self, *, force_refresh=False):
        return {
            "is_complete": True,
            "errors": [],
            "summary": None,
            "positions": [],
            "ranking": None,
            "purchase_plan": {},
            "recommendation": None,
            "decisions": [],
            "events": [],
            "status": None,
        }

    def close(self):
        return None


class BackendApplicationTests(unittest.TestCase):
    def test_factory_creates_fastapi_app(self):
        app = create_app(
            settings=BackendSettings(),
            api_factory=_FakeAPI,
            initialize_runtime=False,
        )
        self.assertEqual(app.title, "Inwestor 5.0 API")
        self.assertEqual(app.version, "5.0 RC0.6")

    def test_routes_are_registered(self):
        app = create_app(
            settings=BackendSettings(),
            api_factory=_FakeAPI,
            initialize_runtime=False,
        )
        paths = app.openapi()["paths"]

        expected = (
            "/api/v1/health",
            "/api/v1/auth/login",
            "/api/v1/auth/logout",
            "/api/v1/auth/me",
            "/api/v1/auth/change-password",
            "/api/v1/users",
            "/api/v1/users/{user_id}",
            "/api/v1/users/{user_id}/enable",
            "/api/v1/users/{user_id}/disable",
            "/api/v1/users/{user_id}/reset-password",
            "/api/v1/portfolio",
            "/api/v1/watchlist",
            "/api/v1/watchlist/filters",
            "/api/v1/watchlist/opportunities",
            "/api/v1/watchlist/{market}/{ticker}",
            "/api/v1/dashboard",
            "/api/v1/dashboard/status",
            "/api/v1/dashboard/recommendation",
            "/api/v1/dashboard/decisions",
            "/api/v1/dashboard/events",
            "/api/v1/dashboard/purchase-plan",
        )

        for path in expected:
            self.assertIn(path, paths)


if __name__ == "__main__":
    unittest.main()
