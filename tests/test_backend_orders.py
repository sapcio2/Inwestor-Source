import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.pending_order_service import (
    InsufficientCashError,
    PendingOrderNotFoundError,
)


ORDER = {
    "id": 1,
    "created_at": "2026-08-02T12:00:00",
    "account_number": "ACC-1",
    "account_type": "ZWYKLY",
    "ticker": "PZU",
    "side": "BUY",
    "quantity": 10.0,
    "limit_price": 50.0,
    "reserved_amount": 500.0,
    "currency": "PLN",
    "status": "ACTIVE",
    "source": "WEB",
    "note": "",
}


class FakeOrdersAPI:
    closed = 0

    def order_list(self, **filters):
        return {
            "total": 1,
            "active_count": 1,
            "reserved_total": 500.0,
            "items": [ORDER],
        }

    def order_get(self, order_id, **kwargs):
        if order_id == 404:
            raise PendingOrderNotFoundError(
                "Brak zlecenia."
            )
        return ORDER

    def order_create(self, **values):
        if values["quantity"] > 100:
            raise InsufficientCashError(
                available=1000,
                required=5000,
            )
        return ORDER

    def order_update(
        self,
        order_id,
        **values,
    ):
        return {
            **ORDER,
            "note": values["note"],
        }

    def order_execute(self, order_id, **kwargs):
        return {
            **ORDER,
            "status": "EXECUTED",
        }

    def order_cancel(self, order_id, **kwargs):
        return {
            **ORDER,
            "status": "CANCELLED",
        }

    def order_delete(self, order_id, **kwargs):
        return ORDER

    def close(self):
        type(self).closed += 1


class BackendOrdersTests(unittest.TestCase):
    def setUp(self):
        FakeOrdersAPI.closed = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeOrdersAPI,
            initialize_runtime=False,
        )
        self.payload = {
            "account_number": "ACC-1",
            "account_type": "ZWYKLY",
            "ticker": "PZU",
            "side": "BUY",
            "quantity": 10,
            "limit_price": 50,
            "currency": "PLN",
            "note": "",
        }

    def test_crud_and_actions(self):
        with TestClient(self.app) as client:
            listing = client.get(
                "/api/v1/orders"
            )
            created = client.post(
                "/api/v1/orders",
                json=self.payload,
            )
            updated = client.put(
                "/api/v1/orders/1",
                json={
                    **self.payload,
                    "note": "zmiana",
                },
            )
            cancelled = client.post(
                "/api/v1/orders/1/cancel"
            )
            deleted = client.delete(
                "/api/v1/orders/1"
            )

        self.assertEqual(
            listing.status_code,
            200,
        )
        self.assertEqual(
            created.status_code,
            201,
        )
        self.assertEqual(
            updated.json()["order"]["note"],
            "zmiana",
        )
        self.assertEqual(
            cancelled.json()["order"]["status"],
            "CANCELLED",
        )
        self.assertEqual(
            deleted.status_code,
            204,
        )

    def test_errors(self):
        with TestClient(self.app) as client:
            missing = client.get(
                "/api/v1/orders/404"
            )
            no_cash = client.post(
                "/api/v1/orders",
                json={
                    **self.payload,
                    "quantity": 101,
                },
            )

        self.assertEqual(
            missing.status_code,
            404,
        )
        self.assertEqual(
            no_cash.status_code,
            409,
        )


if __name__ == "__main__":
    unittest.main()
