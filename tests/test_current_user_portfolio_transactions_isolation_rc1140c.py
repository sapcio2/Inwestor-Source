\
from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch

import pandas as pd

from app.database.migrations import _ensure_multi_user_data_ownership
from app.portfolio.positions import calculate_positions, valued_positions


class CurrentUserPortfolioTransactionsIsolationRC1140cTests(unittest.TestCase):
    def make_conn(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(
            """
            CREATE TABLE auth_users(
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                display_name TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                must_change_password INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '',
                last_login_at TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO auth_users VALUES
              (1,'admin','Admin','x','ADMIN',1,0,'','',''),
              (2,'user2','User 2','x','USER',1,0,'','','');

            CREATE TABLE instruments(
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL
            );
            INSERT INTO instruments VALUES
              ('PZU','PZU.PL','PZU','GPW','PLN'),
              ('AMZN','AMZN.US','Amazon','USA','USD');

            CREATE TABLE trades(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                xtb_id TEXT NOT NULL UNIQUE,
                trade_time TEXT NOT NULL,
                side TEXT NOT NULL,
                ticker TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL DEFAULT 0,
                fee REAL NOT NULL DEFAULT 0,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                source_file TEXT NOT NULL,
                comment TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO trades(xtb_id,trade_time,side,ticker,quantity,price,amount,fee,account_number,account_type,source_file,comment)
            VALUES
              ('t1','2026-01-01','BUY','PZU',10,60,600,0,'111','IKE','a.csv',''),
              ('t2','2026-01-02','BUY','AMZN',2,200,400,0,'222','ZWYKLY','b.csv','');

            CREATE TABLE quotes(
                ticker TEXT PRIMARY KEY,
                provider_ticker TEXT NOT NULL DEFAULT '',
                quote_time TEXT NOT NULL DEFAULT '',
                price REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO quotes VALUES
              ('PZU','','',65,'PLN','TEST'),
              ('AMZN','','',210,'USD','TEST');

            CREATE TABLE fx_rates(pair TEXT PRIMARY KEY, rate REAL NOT NULL);
            INSERT INTO fx_rates VALUES('USDPLN',4.0);

            CREATE TABLE fundamentals(ticker TEXT, market TEXT, sector TEXT);
            CREATE TABLE company_metadata(ticker TEXT, sector TEXT, liquidity_risk TEXT);

            CREATE TABLE cash_operations(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                xtb_id TEXT NOT NULL UNIQUE,
                operation_time TEXT NOT NULL,
                operation_type TEXT NOT NULL,
                ticker TEXT,
                instrument TEXT,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                comment TEXT NOT NULL DEFAULT '',
                source_file TEXT NOT NULL
            );

            CREATE TABLE pending_orders(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                ticker TEXT NOT NULL DEFAULT '',
                side TEXT NOT NULL DEFAULT 'BUY',
                quantity REAL NOT NULL DEFAULT 0,
                limit_price REAL NOT NULL DEFAULT 0,
                reserved_amount REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'PLN',
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                source TEXT NOT NULL DEFAULT 'MANUAL',
                note TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE imports(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_file TEXT NOT NULL,
                imported_at TEXT NOT NULL,
                imported_trades INTEGER NOT NULL DEFAULT 0,
                imported_cash_operations INTEGER NOT NULL DEFAULT 0,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT ''
            );
            """
        )
        _ensure_multi_user_data_ownership(conn)
        # Legacy bootstrap przypisuje oba rekordy adminowi; przenosimy t2 do user2,
        # aby testować faktyczną izolację.
        conn.execute("UPDATE trade_owners SET user_id=2 WHERE trade_id=2")
        conn.commit()
        return conn

    def test_calculate_positions_filters_by_owner(self):
        conn = self.make_conn()
        try:
            admin = calculate_positions(conn, user_id=1)
            user2 = calculate_positions(conn, user_id=2)
            self.assertEqual([r["ticker"] for r in admin], ["PZU"])
            self.assertEqual([r["ticker"] for r in user2], ["AMZN"])
        finally:
            conn.close()

    def test_valued_positions_filters_by_owner(self):
        conn = self.make_conn()
        try:
            admin = valued_positions(conn, user_id=1)
            user2 = valued_positions(conn, user_id=2)
            self.assertEqual([r["ticker"] for r in admin], ["PZU"])
            self.assertEqual([r["ticker"] for r in user2], ["AMZN"])
            self.assertEqual(admin[0]["value_pln"], 650.0)
            self.assertEqual(user2[0]["value_pln"], 1680.0)
        finally:
            conn.close()

    def test_legacy_no_user_id_remains_backward_compatible(self):
        conn = self.make_conn()
        try:
            all_positions = calculate_positions(conn)
            self.assertEqual({r["ticker"] for r in all_positions}, {"PZU","AMZN"})
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
