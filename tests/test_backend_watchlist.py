import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


def _item(
    *,
    ticker="ALE",
    market="GPW",
    enabled=True,
    group_name="WIG20",
    sector="Consumer Cyclical",
    index_name="WIG20",
    signal="KUP 1",
    margin=12.5,
):
    return {
        "id": 1,
        "ticker": ticker,
        "name": ticker,
        "market": market,
        "currency": "PLN",
        "group_name": group_name,
        "sector": sector,
        "index_name": index_name,
        "current_price": 40.0,
        "quote_time": "",
        "buy1": 41.0,
        "buy2": None,
        "buy3": None,
        "fair_value": 50.0,
        "fair_value_source": "MANUAL",
        "margin_of_safety_pct": margin,
        "upside_pct": 25.0,
        "valuation_confidence": 80,
        "valuation_rating": "ATRAKCYJNA",
        "valuation_created_at": "",
        "dividend_yield": None,
        "next_dividend_ex_date": "",
        "next_dividend_payment_date": "",
        "stop_loss": 35.0,
        "take_profit": 50.0,
        "target_weight": 8.0,
        "notes": "",
        "enabled": enabled,
        "signal": signal,
    }


class _FakeWatchlistAPI:
    closed_instances = 0

    def health(self):
        return {
            "database": "OK",
            "schema_version": 405,
            "plugins": 0,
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

    def watchlist_items(
        self,
        *,
        enabled_only=True,
    ):
        items = [
            _item(),
            _item(
                ticker="MSFT",
                market="USA",
                group_name="Technology",
                sector="Technology",
                index_name="NASDAQ100",
                signal="CZEKAJ",
                margin=5.0,
            ),
            _item(
                ticker="OLD",
                enabled=False,
                group_name="Archive",
            ),
        ]

        if enabled_only:
            return [
                item
                for item in items
                if item["enabled"]
            ]

        return items

    def watchlist_item(
        self,
        *,
        market,
        ticker,
    ):
        for item in self.watchlist_items(
            enabled_only=False
        ):
            if (
                item["market"] == market.upper()
                and item["ticker"] == ticker.upper()
            ):
                return item
        return None

    def watchlist_filters(self):
        return {
            "markets": ["GPW", "USA"],
            "groups": [
                "Technology",
                "WIG20",
            ],
            "sectors": [
                "Consumer Cyclical",
                "Technology",
            ],
            "indexes": [
                "NASDAQ100",
                "WIG20",
            ],
        }

    def watchlist_opportunities(
        self,
        *,
        limit=10,
    ):
        return self.watchlist_items()[:limit]

    def close(self):
        type(self).closed_instances += 1


class BackendWatchlistTests(
    unittest.TestCase
):
    def setUp(self):
        _FakeWatchlistAPI.closed_instances = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=_FakeWatchlistAPI,
            initialize_runtime=False,
        )

    def test_default_returns_enabled_items(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/watchlist"
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json()["total"],
            2,
        )

    def test_filters_are_case_insensitive(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/watchlist",
                params={
                    "market": "usa",
                    "group": "technology",
                    "index": "nasdaq100",
                    "search": "mSfT",
                },
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json()["total"],
            1,
        )
        self.assertEqual(
            response.json()["items"][0]["ticker"],
            "MSFT",
        )

    def test_disabled_status(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/watchlist",
                params={
                    "status": "disabled",
                },
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json()["total"],
            1,
        )
        self.assertEqual(
            response.json()["items"][0]["ticker"],
            "OLD",
        )

    def test_filter_metadata(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/watchlist/filters"
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json()["markets"],
            ["GPW", "USA"],
        )

    def test_item_uses_market_and_ticker(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/watchlist/usa/msft"
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json()["ticker"],
            "MSFT",
        )

    def test_missing_item_returns_404(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/watchlist/gpw/missing"
            )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_opportunities_honor_limit(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/watchlist/opportunities",
                params={"limit": 1},
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json()["total"],
            1,
        )

    def test_api_resource_is_closed(self):
        with TestClient(self.app) as client:
            client.get(
                "/api/v1/watchlist"
            )

        self.assertEqual(
            _FakeWatchlistAPI.closed_instances,
            1,
        )


if __name__ == "__main__":
    unittest.main()
