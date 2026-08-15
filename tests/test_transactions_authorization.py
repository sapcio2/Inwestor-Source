from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def transaction_list(self, *, user_id=None, **filters):
        return {
            "total": 0,
            "limit": 200,
            "offset": 0,
            "summary": {
                "buy_count": 0,
                "sell_count": 0,
                "quantity_total": 0.0,
                "turnover_total": 0.0,
                "fees_total": 0.0,
            },
            "items": [],
        }

    def close(self):
        pass


class TransactionsAuthorizationTests(unittest.TestCase):
    def test_route_is_protected(self):
        app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            response = client.get("/api/v1/transactions")
        self.assertEqual(response.status_code, 401)
