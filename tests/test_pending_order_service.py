import sqlite3
from app.database.db import init_schema
import unittest

from app.core.services.pending_order_service import (
    InsufficientCashError,
    PendingOrderConflictError,
    PendingOrderService,
)


def make_connection():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    init_schema(connection)
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS cash_operations (
            id INTEGER PRIMARY KEY,
            xtb_id TEXT UNIQUE,
            operation_time TEXT,
            operation_type TEXT,
            ticker TEXT,
            instrument TEXT,
            amount REAL,
            currency TEXT,
            account_number TEXT,
            account_type TEXT,
            comment TEXT,
            source_file TEXT
        );

        CREATE TABLE IF NOT EXISTS pending_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            account_number TEXT,
            account_type TEXT,
            ticker TEXT,
            side TEXT,
            quantity REAL,
            limit_price REAL,
            reserved_amount REAL,
            currency TEXT,
            status TEXT,
            source TEXT,
            note TEXT
        );

        INSERT INTO cash_operations
        VALUES (
            1, 'cash-1', '2026-01-01', 'Deposit',
            NULL, NULL, 10000, 'PLN',
            'ACC-1', 'ZWYKLY', '', 'test.csv'
        );
        """
    )
    connection.commit()
    return connection


class PendingOrderServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = make_connection()
        self.service = PendingOrderService(
            self.connection
        )

    def tearDown(self):
        self.connection.close()

    def create(self, **changes):
        values = {
            "account_number": "ACC-1",
            "account_type": "ZWYKLY",
            "ticker": "PZU",
            "side": "BUY",
            "quantity": 10,
            "limit_price": 50,
            "currency": "PLN",
            "note": "",
            "source": "TEST",
        }
        values.update(changes)
        return self.service.create_order(**values)

    def test_create_and_list(self):
        order = self.create()
        summary = self.service.list_orders()

        self.assertEqual(
            order.reserved_amount,
            500.0,
        )
        self.assertEqual(
            summary["active_count"],
            1,
        )
        self.assertEqual(
            summary["reserved_total"],
            500.0,
        )

    def test_sell_has_no_reservation(self):
        order = self.create(
            side="SELL"
        )
        self.assertEqual(
            order.reserved_amount,
            0.0,
        )

    def test_insufficient_cash(self):
        with self.assertRaises(
            InsufficientCashError
        ):
            self.create(
                quantity=1000
            )

    def test_edit_reuses_reservation(self):
        order = self.create(
            quantity=100,
            limit_price=50,
        )
        updated = self.service.update_order(
            order.id,
            account_number="ACC-1",
            account_type="ZWYKLY",
            ticker="PZU",
            side="BUY",
            quantity=110,
            limit_price=50,
            currency="PLN",
            note="",
        )
        self.assertEqual(
            updated.reserved_amount,
            5500.0,
        )

    def test_cancel_and_delete(self):
        order = self.create()
        self.service.cancel_order(order.id)
        self.service.delete_order(order.id)
        self.assertEqual(
            self.service.list_orders()["total"],
            0,
        )

    def test_active_delete_is_rejected(self):
        order = self.create()
        with self.assertRaises(
            PendingOrderConflictError
        ):
            self.service.delete_order(
                order.id
            )


if __name__ == "__main__":
    unittest.main()
