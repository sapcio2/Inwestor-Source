from __future__ import annotations

import sqlite3
import unittest
from dataclasses import dataclass
from unittest.mock import patch

from app.api.internal import InwestorAPI
from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership


@dataclass
class _Item:
    id: int
    ticker: str
    name: str
    market: str
    currency: str
    group_name: str
    sector: str
    index_name: str
    current_price: float
    quote_time: str
    buy1: float | None
    buy2: float | None
    buy3: float | None
    fair_value: float | None
    fair_value_source: str
    margin_of_safety_pct: float | None
    upside_pct: float | None
    valuation_confidence: int | None
    valuation_rating: str
    valuation_created_at: str
    dividend_yield: float | None
    next_dividend_ex_date: str
    next_dividend_payment_date: str
    stop_loss: float | None
    take_profit: float | None
    target_weight: float | None
    notes: str
    enabled: bool
    signal: str


class WatchlistUserIsolationRC1140gTests(unittest.TestCase):
    def _conn(self):
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        init_schema(conn)

        conn.execute("DELETE FROM auth_users")
        conn.execute(
            """
            INSERT INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(1,'webadmin','Administrator','x','ADMIN',1,0,'2026-01-01','2026-01-01','')
            """
        )
        conn.execute(
            """
            INSERT INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(2,'sapcio2','Sapcio2','x','USER',1,0,'2026-01-01','2026-01-01','')
            """
        )

        conn.execute("DELETE FROM watchlist")
        conn.execute(
            """
            INSERT INTO watchlist(
                id,ticker,name,market,currency,group_name,sector,index_name,
                buy1,buy2,buy3,fair_value,fair_value_source,
                stop_loss,take_profit,target_weight,notes,enabled
            ) VALUES(
                10,'1AT','Atal','GPW','PLN','sWIG80','Deweloperzy','sWIG80',
                60,55,50,80,'MANUAL',45,90,5,'admin note',1
            )
            """
        )
        conn.commit()
        return conn

    def _base_item(self):
        return _Item(
            id=10, ticker="1AT", name="Atal", market="GPW", currency="PLN",
            group_name="sWIG80", sector="Deweloperzy", index_name="sWIG80",
            current_price=70.0, quote_time="2026-08-15",
            buy1=60, buy2=55, buy3=50, fair_value=80,
            fair_value_source="MANUAL", margin_of_safety_pct=12.5,
            upside_pct=14.2857, valuation_confidence=70,
            valuation_rating="OK", valuation_created_at="",
            dividend_yield=None, next_dividend_ex_date="",
            next_dividend_payment_date="", stop_loss=45, take_profit=90,
            target_weight=5, notes="admin note", enabled=True, signal="CZEKAJ",
        )

    def test_legacy_watchlist_is_assigned_only_to_admin(self):
        conn = self._conn()
        try:
            _ensure_multi_user_data_ownership(conn)
            admin = conn.execute(
                "SELECT * FROM user_watchlist_settings WHERE user_id=1 AND watchlist_id=10"
            ).fetchone()
            user = conn.execute(
                "SELECT * FROM user_watchlist_settings WHERE user_id=2"
            ).fetchall()
            self.assertIsNotNone(admin)
            self.assertEqual(admin["notes"], "admin note")
            self.assertEqual(user, [])
        finally:
            conn.close()

    def test_user_without_membership_sees_empty_watchlist(self):
        conn = self._conn()
        try:
            _ensure_multi_user_data_ownership(conn)
            api = InwestorAPI(conn)
            with patch(
                "app.api.internal.watchlist_service.get_items",
                return_value=[self._base_item()],
            ):
                self.assertEqual(api.watchlist_items(user_id=2), [])
                admin = api.watchlist_items(user_id=1)

            self.assertEqual(len(admin), 1)
            self.assertEqual(admin[0]["ticker"], "1AT")
        finally:
            conn.close()

    def test_user_levels_are_independent_from_global_watchlist(self):
        conn = self._conn()
        try:
            _ensure_multi_user_data_ownership(conn)
            conn.execute(
                """
                INSERT INTO user_watchlist_settings(
                    user_id,watchlist_id,enabled,group_name,buy1,buy2,buy3,
                    fair_value,fair_value_source,stop_loss,take_profit,
                    target_weight,notes
                ) VALUES(2,10,1,'Moje',65,60,55,85,'MANUAL',50,95,4,'sapcio2')
                """
            )
            conn.commit()

            api = InwestorAPI(conn)

            with patch(
                "app.api.internal.watchlist_service.get_items",
                return_value=[self._base_item()],
            ):
                updated = api.watchlist_update_levels(
                    market="GPW",
                    ticker="1AT",
                    user_id=2,
                    values={
                        "buy1": 66,
                        "buy2": 61,
                        "buy3": 56,
                        "notes": "private",
                    },
                )

            self.assertEqual(updated["buy1"], 66)
            self.assertEqual(updated["notes"], "private")

            global_row = conn.execute(
                "SELECT buy1,notes FROM watchlist WHERE id=10"
            ).fetchone()
            admin_row = conn.execute(
                """
                SELECT buy1,notes
                FROM user_watchlist_settings
                WHERE user_id=1 AND watchlist_id=10
                """
            ).fetchone()
            user_row = conn.execute(
                """
                SELECT buy1,notes
                FROM user_watchlist_settings
                WHERE user_id=2 AND watchlist_id=10
                """
            ).fetchone()

            self.assertEqual(global_row["buy1"], 60)
            self.assertEqual(global_row["notes"], "admin note")
            self.assertEqual(admin_row["buy1"], 60)
            self.assertEqual(admin_row["notes"], "admin note")
            self.assertEqual(user_row["buy1"], 66)
            self.assertEqual(user_row["notes"], "private")
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
