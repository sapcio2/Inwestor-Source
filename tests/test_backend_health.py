import unittest

from fastapi.testclient import TestClient

from app.backend.application import (
    create_app,
)
from app.backend.config import (
    BackendSettings,
)


class _FakeAPI:
    closed_instances = 0

    def health(self):
        return {
            "database": "OK",
            "schema_version": 405,
            "plugins": 7,
        }

    def close(self):
        type(self).closed_instances += 1


class BackendHealthTests(
    unittest.TestCase
):
    def setUp(self):
        _FakeAPI.closed_instances = 0
        self.app = create_app(
            settings=BackendSettings(),
            api_factory=_FakeAPI,
            initialize_runtime=False,
        )

    def test_health_returns_stable_contract(
        self,
    ):
        with TestClient(
            self.app
        ) as client:
            response = client.get(
                "/health"
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "service": (
                    "inwestor-backend"
                ),
                "version": "5.0 RC0.6",
                "database": "OK",
                "schema_version": 405,
                "plugins": 7,
            },
        )

    def test_api_resource_is_closed(
        self,
    ):
        with TestClient(
            self.app
        ) as client:
            client.get("/health")

        self.assertEqual(
            _FakeAPI.closed_instances,
            1,
        )

    def test_openapi_is_available(self):
        with TestClient(
            self.app
        ) as client:
            response = client.get(
                "/openapi.json"
            )

        self.assertEqual(
            response.status_code,
            200,
        )
        self.assertIn(
            "/api/v1/health",
            response.json()["paths"],
        )


if __name__ == "__main__":
    unittest.main()
