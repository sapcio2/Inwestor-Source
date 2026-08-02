import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class _FakePortfolioAPI:
    closed_instances = 0

    def health(self):
        return {
            "database": "OK",
            "schema_version": 405,
            "plugins": 0,
        }

    def portfolio_summary(self):
        return {
            "position_count": 2,
            "value_pln": 12500.50,
            "gain_pln": 830.25,
            "positions": [
                {
                    "ticker": "PZU",
                    "market": "GPW",
                    "quantity": 50,
                    "value_pln": 3500.0,
                },
                {
                    "ticker": "MSFT",
                    "market": "USA",
                    "quantity": 10,
                    "value_pln": 9000.5,
                },
            ],
        }

    def close(self):
        type(self).closed_instances += 1


class BackendPortfolioTests(
    unittest.TestCase
):
    def setUp(self):
        _FakePortfolioAPI.closed_instances = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=_FakePortfolioAPI,
            initialize_runtime=False,
        )

    def test_portfolio_returns_stable_contract(
        self,
    ):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/portfolio"
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json()["position_count"],
            2,
        )
        self.assertEqual(
            response.json()["value_pln"],
            12500.5,
        )
        self.assertEqual(
            response.json()["gain_pln"],
            830.25,
        )
        self.assertEqual(
            len(response.json()["positions"]),
            2,
        )

    def test_api_resource_is_closed(self):
        with TestClient(self.app) as client:
            client.get("/api/v1/portfolio")

        self.assertEqual(
            _FakePortfolioAPI.closed_instances,
            1,
        )

    def test_portfolio_is_in_openapi(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/openapi.json"
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertIn(
            "/api/v1/portfolio",
            response.json()["paths"],
        )


if __name__ == "__main__":
    unittest.main()
