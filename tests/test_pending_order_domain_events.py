from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch

from app.core.event_bus import EventBus
from app.core.services.pending_order_service import PendingOrderService


class PendingOrderServiceDomainEventTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            '''
            CREATE TABLE pending_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                account_number TEXT NOT NULL,
                account_type TEXT NOT NULL,
                ticker TEXT NOT NULL,
                side TEXT NOT NULL,
                quantity REAL NOT NULL,
                limit_price REAL NOT NULL,
                reserved_amount REAL NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                source TEXT NOT NULL,
                note TEXT NOT NULL
            )
            '''
        )
        self.bus = EventBus()
        self.events = []
        self.bus.subscribe("*", self.events.append)
        self.service = PendingOrderService(
            self.connection,
            event_bus_instance=self.bus,
        )
        self.cash_patch = patch(
            "app.core.services.pending_order_service.cash_summary"
        )
        mocked_cash = self.cash_patch.start()
        mocked_cash.return_value.available_by_account = {"ACC-1": 100000.0}

    def tearDown(self) -> None:
        self.cash_patch.stop()
        self.connection.close()

    def _create(self):
        return self.service.create_order(
            account_number="ACC-1",
            account_type="ZWYKLY",
            ticker="PZU",
            side="BUY",
            quantity=10,
            limit_price=50,
            currency="PLN",
            note="",
            source="WEB",
        )

    def test_create_emits_event_after_success(self) -> None:
        order = self._create()
        self.assertEqual(self.events[-1].name, "orders.created")
        self.assertEqual(self.events[-1].payload["order_id"], order.id)

    def test_update_emits_event(self) -> None:
        order = self._create()
        self.events.clear()
        updated = self.service.update_order(
            order.id,
            account_number="ACC-1",
            account_type="ZWYKLY",
            ticker="PZU",
            side="BUY",
            quantity=12,
            limit_price=49,
            currency="PLN",
            note="zmiana",
        )
        self.assertEqual(updated.note, "zmiana")
        self.assertEqual(self.events[-1].name, "orders.updated")

    def test_execute_emits_event(self) -> None:
        order = self._create()
        self.events.clear()
        executed = self.service.execute_order(order.id)
        self.assertEqual(executed.status, "EXECUTED")
        self.assertEqual(self.events[-1].name, "orders.executed")

    def test_cancel_emits_event(self) -> None:
        order = self._create()
        self.events.clear()
        cancelled = self.service.cancel_order(order.id)
        self.assertEqual(cancelled.status, "CANCELLED")
        self.assertEqual(self.events[-1].name, "orders.cancelled")

    def test_delete_emits_event(self) -> None:
        order = self._create()
        self.service.cancel_order(order.id)
        self.events.clear()
        deleted = self.service.delete_order(order.id)
        self.assertEqual(deleted.id, order.id)
        self.assertEqual(self.events[-1].name, "orders.deleted")

    def test_failed_create_emits_nothing(self) -> None:
        with self.assertRaises(Exception):
            self.service.create_order(
                account_number="",
                account_type="ZWYKLY",
                ticker="PZU",
                side="BUY",
                quantity=10,
                limit_price=50,
                currency="PLN",
                note="",
                source="WEB",
            )
        self.assertEqual(self.events, [])
