from __future__ import annotations

import sqlite3
import unittest

from app.api.internal import InwestorAPI
from app.core.services.pending_order_service import PendingOrderNotFoundError


class CurrentUserOrdersIsolationRC1140dTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE pending_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                ticker TEXT NOT NULL,
                side TEXT NOT NULL,
                quantity REAL NOT NULL,
                limit_price REAL NOT NULL,
                reserved_amount REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'PLN',
                status TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE pending_order_owners (
                pending_order_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY(pending_order_id, user_id)
            );
            """
        )
        self.api = InwestorAPI(connection=self.connection, initialize_schema=False)
        self.connection.execute(
            """
            INSERT INTO pending_orders(
                id, created_at, account_number, account_type, ticker,
                side, quantity, limit_price, reserved_amount,
                currency, status, source, note
            )
            VALUES
                (1,'2026-08-15','A1','ZWYKŁY','AAA','BUY',1,10,10,'PLN','ACTIVE','TEST',''),
                (2,'2026-08-15','B1','ZWYKŁY','BBB','BUY',1,20,20,'PLN','ACTIVE','TEST','')
            """
        )
        self.connection.executemany(
            "INSERT INTO pending_order_owners(pending_order_id,user_id) VALUES(?,?)",
            [(1, 1), (2, 2)],
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def _tickers(self, payload):
        result = []
        for value in payload.values():
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict) and item.get("ticker"):
                        result.append(item["ticker"])
        return result

    def test_list_is_user_scoped(self):
        self.assertEqual(self._tickers(self.api.order_list(user_id=1)), ["AAA"])
        self.assertEqual(self._tickers(self.api.order_list(user_id=2)), ["BBB"])

    def test_get_foreign_order_is_hidden(self):
        self.assertEqual(self.api.order_get(1, user_id=1)["ticker"], "AAA")
        with self.assertRaises(PendingOrderNotFoundError):
            self.api.order_get(2, user_id=1)

    def test_mutations_reject_foreign_order(self):
        for method in (
            self.api.order_execute,
            self.api.order_cancel,
            self.api.order_delete,
        ):
            with self.subTest(method=method.__name__):
                with self.assertRaises(PendingOrderNotFoundError):
                    method(2, user_id=1)

    def test_legacy_no_user_id_remains_available(self):
        self.assertEqual(self.api.order_get(2)["ticker"], "BBB")


if __name__ == "__main__":
    unittest.main()
