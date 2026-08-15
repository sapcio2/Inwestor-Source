from __future__ import annotations

import sqlite3
import unittest

from app.database.migrations import TARGET_SCHEMA_VERSION, migrate


class MultiUserDataOwnershipFoundationRC1140bTests(unittest.TestCase):
    def make_connection(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(
            """
            CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL, description TEXT NOT NULL);
            INSERT INTO schema_migrations VALUES(407,'2026-08-15T00:00:00','baseline');

            CREATE TABLE auth_users(
                id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL DEFAULT '', password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'USER', enabled INTEGER NOT NULL DEFAULT 1,
                must_change_password INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL, last_login_at TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO auth_users(username,display_name,password_hash,role,enabled,must_change_password,created_at,updated_at,last_login_at)
            VALUES ('admin','Administrator','x','ADMIN',1,0,'','',''), ('user2','User 2','x','USER',1,0,'','','');

            CREATE TABLE instruments(ticker TEXT PRIMARY KEY,ticker_full TEXT NOT NULL,name TEXT NOT NULL,market TEXT NOT NULL,currency TEXT NOT NULL);
            INSERT INTO instruments VALUES('PZU','PZU.PL','PZU','GPW','PLN');

            CREATE TABLE trades(
                id INTEGER PRIMARY KEY AUTOINCREMENT,xtb_id TEXT NOT NULL UNIQUE,trade_time TEXT NOT NULL,
                side TEXT NOT NULL,ticker TEXT NOT NULL,quantity REAL NOT NULL,price REAL NOT NULL,
                amount REAL NOT NULL DEFAULT 0,fee REAL NOT NULL DEFAULT 0,account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',source_file TEXT NOT NULL,comment TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(ticker) REFERENCES instruments(ticker)
            );
            INSERT INTO trades(xtb_id,trade_time,side,ticker,quantity,price,amount,fee,account_number,account_type,source_file,comment)
            VALUES('t1','2026-01-01','BUY','PZU',10,60,600,0,'111','IKE','x.csv','');

            CREATE TABLE cash_operations(
                id INTEGER PRIMARY KEY AUTOINCREMENT,xtb_id TEXT NOT NULL UNIQUE,operation_time TEXT NOT NULL,
                operation_type TEXT NOT NULL,ticker TEXT,instrument TEXT,amount REAL NOT NULL,currency TEXT NOT NULL,
                account_number TEXT NOT NULL DEFAULT '',account_type TEXT NOT NULL DEFAULT '',comment TEXT NOT NULL DEFAULT '',source_file TEXT NOT NULL
            );
            INSERT INTO cash_operations(xtb_id,operation_time,operation_type,ticker,instrument,amount,currency,account_number,account_type,comment,source_file)
            VALUES('c1','2026-01-01','Deposit',NULL,NULL,1000,'PLN','111','IKE','','x.csv');

            CREATE TABLE pending_orders(
                id INTEGER PRIMARY KEY AUTOINCREMENT,created_at TEXT NOT NULL,account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',ticker TEXT NOT NULL DEFAULT '',side TEXT NOT NULL DEFAULT 'BUY',
                quantity REAL NOT NULL DEFAULT 0,limit_price REAL NOT NULL DEFAULT 0,reserved_amount REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'PLN',status TEXT NOT NULL DEFAULT 'ACTIVE',source TEXT NOT NULL DEFAULT 'MANUAL',note TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO pending_orders(created_at,account_number,account_type,ticker,side,quantity,limit_price,reserved_amount,currency,status,source,note)
            VALUES('','111','IKE','PZU','BUY',1,50,50,'PLN','ACTIVE','MANUAL','');

            CREATE TABLE imports(
                id INTEGER PRIMARY KEY AUTOINCREMENT,source_file TEXT NOT NULL,imported_at TEXT NOT NULL,
                imported_trades INTEGER NOT NULL DEFAULT 0,imported_cash_operations INTEGER NOT NULL DEFAULT 0,
                account_number TEXT NOT NULL DEFAULT '',account_type TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO imports(source_file,imported_at,account_number,account_type) VALUES('x.csv','','111','IKE');
            """
        )
        return conn

    def test_target_schema_remains_407_for_profile_compatibility(self):
        self.assertEqual(TARGET_SCHEMA_VERSION, 407)

    def test_foundation_backfills_existing_rows_to_admin(self):
        conn = self.make_connection()
        try:
            self.assertEqual(migrate(conn), 407)
            for table in ("investment_accounts","trade_owners","cash_operation_owners","pending_order_owners","import_owners"):
                self.assertIsNotNone(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())
            self.assertEqual(conn.execute("SELECT user_id FROM trade_owners WHERE trade_id=1").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT user_id FROM cash_operation_owners WHERE cash_operation_id=1").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT user_id FROM pending_order_owners WHERE pending_order_id=1").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT user_id FROM import_owners WHERE import_id=1").fetchone()[0], 1)
            self.assertEqual(tuple(conn.execute("SELECT user_id,broker,account_number,account_type FROM investment_accounts").fetchone()), (1,"XTB","111","IKE"))
        finally:
            conn.close()

    def test_new_user_gets_no_legacy_private_rows(self):
        conn = self.make_connection()
        try:
            migrate(conn)
            for table in ("trade_owners","cash_operation_owners","pending_order_owners","import_owners","investment_accounts"):
                self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=2").fetchone()[0], 0, table)
        finally:
            conn.close()

    def test_empty_database_remains_migration_compatible(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        try:
            self.assertEqual(migrate(conn), 407)
            self.assertIsNotNone(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='investment_accounts'").fetchone())
        finally:
            conn.close()

    def test_minimal_407_database_without_private_tables_is_safe(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript(
            """
            CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY,applied_at TEXT NOT NULL,description TEXT NOT NULL);
            INSERT INTO schema_migrations VALUES(407,'','');
            CREATE TABLE auth_users(
                id INTEGER PRIMARY KEY,username TEXT NOT NULL,display_name TEXT NOT NULL DEFAULT '',password_hash TEXT NOT NULL,
                role TEXT NOT NULL,enabled INTEGER NOT NULL DEFAULT 1,must_change_password INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL DEFAULT '',last_login_at TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO auth_users VALUES(1,'admin','Admin','x','ADMIN',1,0,'','','');
            """
        )
        try:
            self.assertEqual(migrate(conn), 407)
            self.assertIsNotNone(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='investment_accounts'").fetchone())
            self.assertIsNone(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='trade_owners'").fetchone())
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
