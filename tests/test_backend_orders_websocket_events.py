from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.event_bus import EventBus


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


class PublishingOrdersAPI:
    def __init__(self, bus: EventBus) -> None:
        self.bus = bus

    def order_create(self, **values):
        self.bus.publish(
            "orders.created",
            order_id=1,
            ticker="PZU",
            status="ACTIVE",
            side="BUY",
            account_number="ACC-1",
        )
        return ORDER

    def close(self):
        pass


class OrdersDomainEventWebSocketTests(unittest.TestCase):
    def test_created_order_reaches_websocket_client(self) -> None:
        bus = EventBus()
        app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=lambda: PublishingOrdersAPI(bus),
            initialize_runtime=False,
            event_bus_instance=bus,
        )

        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                websocket.receive_json()
                response = client.post(
                    "/api/v1/orders",
                    json={
                        "account_number": "ACC-1",
                        "account_type": "ZWYKLY",
                        "ticker": "PZU",
                        "side": "BUY",
                        "quantity": 10,
                        "limit_price": 50,
                        "currency": "PLN",
                        "note": "",
                    },
                )
                event = websocket.receive_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(event["type"], "event")
        self.assertEqual(event["payload"]["event"], "orders.created")
        self.assertEqual(event["payload"]["data"]["ticker"], "PZU")
