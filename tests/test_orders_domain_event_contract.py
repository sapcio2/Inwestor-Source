from __future__ import annotations

import unittest

from app.core.event_bus import EventBus
from app.core.services.pending_order_service import PendingOrderService


class OrdersDomainEventContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bus = EventBus()
        self.events = []
        self.bus.subscribe("*", self.events.append)

    def test_event_names_are_stable(self) -> None:
        self.assertEqual(PendingOrderService.EVENT_CREATED, "orders.created")
        self.assertEqual(PendingOrderService.EVENT_UPDATED, "orders.updated")
        self.assertEqual(PendingOrderService.EVENT_EXECUTED, "orders.executed")
        self.assertEqual(PendingOrderService.EVENT_CANCELLED, "orders.cancelled")
        self.assertEqual(PendingOrderService.EVENT_DELETED, "orders.deleted")

    def test_publish_payload_contains_order_identity(self) -> None:
        service = object.__new__(PendingOrderService)
        service._event_bus = self.bus
        service._publish(
            "orders.updated",
            {
                "id": 17,
                "ticker": "PZU",
                "status": "ACTIVE",
                "side": "BUY",
                "account_number": "ACC-1",
            },
        )
        event = self.events[0]
        self.assertEqual(event.name, "orders.updated")
        self.assertEqual(event.payload["order_id"], 17)
        self.assertEqual(event.payload["ticker"], "PZU")
        self.assertEqual(event.payload["status"], "ACTIVE")
        self.assertEqual(event.payload["side"], "BUY")
        self.assertEqual(event.payload["account_number"], "ACC-1")

    def test_publish_accepts_order_object(self) -> None:
        class Order:
            id = 5
            ticker = "MSFT"
            status = "CANCELLED"
            side = "SELL"
            account_number = "ACC-2"

        service = object.__new__(PendingOrderService)
        service._event_bus = self.bus
        service._publish("orders.cancelled", Order())

        event = self.events[0]
        self.assertEqual(event.payload["order_id"], 5)
        self.assertEqual(event.payload["ticker"], "MSFT")
