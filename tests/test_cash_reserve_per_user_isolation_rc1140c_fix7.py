from __future__ import annotations

import sqlite3
import unittest

from app.decision.capital_management import (
    cash_reserve_pct,
    save_cash_reserve_pct,
    user_cash_reserve_pct,
    save_user_cash_reserve_pct,
)


class CashReservePerUserIsolationRC1140cFix7Tests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE capital_settings(
                key TEXT PRIMARY KEY,
                value REAL NOT NULL
            );
            CREATE TABLE auth_users(
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                role TEXT NOT NULL
            );
            INSERT INTO auth_users(id,username,role) VALUES
                (1,'admin','ADMIN'),
                (2,'user-a','USER'),
                (3,'user-b','USER');
            """
        )
        save_cash_reserve_pct(self.connection, 25.0)

    def tearDown(self):
        self.connection.close()

    def test_new_users_do_not_inherit_global_admin_reserve(self):
        self.assertEqual(cash_reserve_pct(self.connection), 25.0)
        self.assertEqual(user_cash_reserve_pct(self.connection, 1), 25.0)
        self.assertEqual(user_cash_reserve_pct(self.connection, 2), 10.0)
        self.assertEqual(user_cash_reserve_pct(self.connection, 3), 10.0)

    def test_user_change_does_not_change_other_accounts(self):
        save_user_cash_reserve_pct(self.connection, 2, 35.0)

        self.assertEqual(user_cash_reserve_pct(self.connection, 2), 35.0)
        self.assertEqual(user_cash_reserve_pct(self.connection, 3), 10.0)
        self.assertEqual(user_cash_reserve_pct(self.connection, 1), 25.0)
        self.assertEqual(cash_reserve_pct(self.connection), 25.0)

    def test_admin_can_override_legacy_value_without_touching_global(self):
        save_user_cash_reserve_pct(self.connection, 1, 18.0)

        self.assertEqual(user_cash_reserve_pct(self.connection, 1), 18.0)
        self.assertEqual(cash_reserve_pct(self.connection), 25.0)


if __name__ == "__main__":
    unittest.main()
