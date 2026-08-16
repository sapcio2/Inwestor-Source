from __future__ import annotations

import sqlite3
import unittest

from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership
from app.services.portfolio_simulator import current_portfolio, simulate


class PortfolioSimulationInputUserScopeRC1140kFix1Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(1,'webadmin','Admin','x','ADMIN',1,0,'','','')"""
        )
        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(2,'sapcio2','Sapcio2','x','USER',1,0,'','','')"""
        )

        self.conn.execute(
            """
            INSERT OR REPLACE INTO instruments(
                ticker,ticker_full,name,market,currency
            ) VALUES('AAA','AAA.PL','Admin SA','GPW','PLN')
            """
        )
        self.conn.execute(
            """
            INSERT OR REPLACE INTO instruments(
                ticker,ticker_full,name,market,currency
            ) VALUES('BBB','BBB.PL','User SA','GPW','PLN')
            """
        )
        self.conn.execute(
            """
            INSERT OR REPLACE INTO quotes(
                ticker,price,quote_time
            ) VALUES('AAA',10.0,'2026-08-16T10:00:00')
            """
        )
        self.conn.execute(
            """
            INSERT OR REPLACE INTO quotes(
                ticker,price,quote_time
            ) VALUES('BBB',20.0,'2026-08-16T10:00:00')
            """
        )

        admin_trade = self._insert_trade(
            xtb_id="fixture-admin-1",
            ticker="AAA",
            quantity=10.0,
            price=8.0,
            account_number="ADMIN",
        )
        user_trade = self._insert_trade(
            xtb_id="fixture-user-1",
            ticker="BBB",
            quantity=5.0,
            price=15.0,
            account_number="USER",
        )

        _ensure_multi_user_data_ownership(self.conn)

        self.conn.execute(
            "DELETE FROM trade_owners WHERE trade_id=?",
            (int(user_trade),),
        )
        self.conn.execute(
            "INSERT INTO trade_owners(trade_id,user_id) VALUES(?,?)",
            (int(user_trade), 2),
        )

        self.conn.execute(
            "DELETE FROM trade_owners WHERE trade_id=?",
            (int(admin_trade),),
        )
        self.conn.execute(
            "INSERT INTO trade_owners(trade_id,user_id) VALUES(?,?)",
            (int(admin_trade), 1),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def _insert_trade(
        self,
        *,
        xtb_id: str,
        ticker: str,
        quantity: float,
        price: float,
        account_number: str,
    ) -> int:
        known = {
            "xtb_id": xtb_id,
            "trade_time": "2026-08-01T10:00:00",
            "side": "BUY",
            "ticker": ticker,
            "quantity": quantity,
            "price": price,
            "fee": 0.0,
            "account_number": account_number,
            "account_type": "ZWYKLY",
            "amount": quantity * price,
        }

        columns = []
        values = []

        for row in self.conn.execute("PRAGMA table_info(trades)").fetchall():
            name = str(row["name"])
            col_type = str(row["type"] or "").upper()
            notnull = bool(row["notnull"])
            default = row["dflt_value"]
            pk = bool(row["pk"])

            if pk:
                continue

            if name in known:
                columns.append(name)
                values.append(known[name])
                continue

            # Omit optional/defaulted columns and let SQLite use schema defaults.
            if not notnull or default is not None:
                continue

            # Future-proof fixture for required columns added by schema migrations.
            columns.append(name)
            if "INT" in col_type or "REAL" in col_type or "NUM" in col_type:
                values.append(0)
            else:
                values.append(f"fixture-{name}")

        placeholders = ",".join("?" for _ in columns)
        sql = (
            f"INSERT INTO trades({','.join(columns)}) "
            f"VALUES({placeholders})"
        )
        cursor = self.conn.execute(sql, values)
        return int(cursor.lastrowid)

    def test_current_portfolio_is_isolated_per_user(self):
        admin = current_portfolio(self.conn, user_id=1)
        user = current_portfolio(self.conn, user_id=2)

        self.assertEqual(set(admin), {"AAA"})
        self.assertEqual(set(user), {"BBB"})
        self.assertEqual(float(admin["AAA"]["shares"]), 10.0)
        self.assertEqual(float(user["BBB"]["shares"]), 5.0)

    def test_user_without_trades_gets_empty_portfolio(self):
        self.conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(3,'empty','Empty','x','USER',1,0,'','','')"""
        )
        self.conn.commit()

        self.assertEqual(current_portfolio(self.conn, user_id=3), {})

    def test_simulate_uses_only_current_users_portfolio(self):
        admin = simulate(
            self.conn,
            actions=[],
            starting_cash_pln=0,
            max_position_pct=100,
            user_id=1,
        )
        user = simulate(
            self.conn,
            actions=[],
            starting_cash_pln=0,
            max_position_pct=100,
            user_id=2,
        )

        self.assertEqual(
            [row["ticker"] for row in admin["positions"]],
            ["AAA"],
        )
        self.assertEqual(
            [row["ticker"] for row in user["positions"]],
            ["BBB"],
        )
        self.assertEqual(
            float(admin["initial_positions_value_pln"]),
            100.0,
        )
        self.assertEqual(
            float(user["initial_positions_value_pln"]),
            100.0,
        )

    def test_legacy_none_scope_still_sees_global_portfolio(self):
        portfolio = current_portfolio(self.conn)
        self.assertEqual(set(portfolio), {"AAA", "BBB"})

        result = simulate(
            self.conn,
            actions=[],
            starting_cash_pln=0,
            max_position_pct=100,
        )
        self.assertEqual(
            {row["ticker"] for row in result["positions"]},
            {"AAA", "BBB"},
        )


if __name__ == "__main__":
    unittest.main()
