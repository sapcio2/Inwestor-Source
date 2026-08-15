from __future__ import annotations

import sqlite3
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.api.internal import InwestorAPI
from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership


@dataclass
class _WatchlistItem:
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


class WatchlistLevelSavePrivateIsolationRC1140gFix7Tests(unittest.TestCase):
    def _conn(self):
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        conn.row_factory = sqlite3.Row
        init_schema(conn)

        conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(
                1,'webadmin','Administrator','x','ADMIN',1,0,
                '2026-01-01','2026-01-01',''
            )"""
        )
        conn.execute(
            """INSERT OR IGNORE INTO auth_users(
                id,username,display_name,password_hash,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(
                2,'sapcio2','Sapcio2','x','USER',1,0,
                '2026-01-01','2026-01-01',''
            )"""
        )

        _ensure_multi_user_data_ownership(conn)

        conn.execute("DELETE FROM user_watchlist_settings")
        conn.execute("DELETE FROM watchlist")

        conn.execute(
            """INSERT INTO watchlist(
                id,ticker,name,market,currency,group_name,sector,index_name,
                buy1,buy2,buy3,fair_value,fair_value_source,
                stop_loss,take_profit,target_weight,notes,enabled
            ) VALUES(
                10,'PZU','PZU','GPW','PLN','WIG20','','WIG20',
                67.5,65.0,62.0,80.0,'MANUAL',
                58.0,90.0,5.0,'admin legacy note',1
            )"""
        )
        conn.execute(
            """INSERT INTO user_watchlist_settings(
                user_id,watchlist_id,enabled,group_name,
                buy1,buy2,buy3,fair_value,fair_value_source,
                stop_loss,take_profit,target_weight,notes
            ) VALUES(
                1,10,1,'WIG20',
                67.5,65.0,62.0,80.0,'MANUAL',
                58.0,90.0,5.0,'admin-private'
            )"""
        )
        conn.commit()
        return conn

    def test_group_import_does_not_copy_private_levels(self):
        conn = self._conn()
        try:
            api = InwestorAPI(conn)
            with patch(
                "app.api.internal.watchlist_service.import_group",
                return_value=SimpleNamespace(),
            ):
                result = api.watchlist_import_group(
                    user_id=2,
                    group_name="WIG20",
                )

            self.assertEqual(result["added"], 1)

            user = conn.execute(
                """SELECT buy1,buy2,buy3,fair_value,fair_value_source,
                          stop_loss,take_profit,target_weight,notes,group_name
                   FROM user_watchlist_settings
                   WHERE user_id=2 AND watchlist_id=10"""
            ).fetchone()

            self.assertEqual(user["group_name"], "WIG20")
            for key in (
                "buy1",
                "buy2",
                "buy3",
                "fair_value",
                "stop_loss",
                "take_profit",
                "target_weight",
            ):
                self.assertIsNone(user[key])

            self.assertEqual(user["fair_value_source"], "")
            self.assertEqual(user["notes"], "")

            admin = conn.execute(
                """SELECT buy1,buy2,buy3,notes
                   FROM user_watchlist_settings
                   WHERE user_id=1 AND watchlist_id=10"""
            ).fetchone()

            self.assertEqual(
                tuple(admin),
                (67.5, 65.0, 62.0, "admin-private"),
            )
        finally:
            conn.close()

    def test_frontend_wires_update_levels(self):
        app_js = Path("app/frontend/app.js").read_text(encoding="utf-8")
        watchlist_js = Path("app/frontend/watchlist.js").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "watchlistView.configure({\n"
            "  updateLevels: updateWatchlistLevels,\n"
            "});",
            app_js,
        )
        self.assertIn(
            "const updated = await this.updateLevels(",
            watchlist_js,
        )
        self.assertIn(
            "this.closeEditor(); this.render();",
            watchlist_js,
        )

    def test_user_level_update_does_not_modify_admin(self):
        conn = self._conn()
        try:
            api = InwestorAPI(conn)

            conn.execute(
                """INSERT INTO user_watchlist_settings(
                    user_id,watchlist_id,enabled,group_name,
                    fair_value_source,notes
                ) VALUES(
                    2,10,1,'WIG20','',''
                )"""
            )
            conn.commit()

            base = _WatchlistItem(
                id=10,
                ticker="PZU",
                name="PZU",
                market="GPW",
                currency="PLN",
                group_name="WIG20",
                sector="",
                index_name="WIG20",
                current_price=70.0,
                quote_time="",
                buy1=67.5,
                buy2=65.0,
                buy3=62.0,
                fair_value=80.0,
                fair_value_source="MANUAL",
                margin_of_safety_pct=None,
                upside_pct=None,
                valuation_confidence=None,
                valuation_rating="",
                valuation_created_at="",
                dividend_yield=None,
                next_dividend_ex_date="",
                next_dividend_payment_date="",
                stop_loss=58.0,
                take_profit=90.0,
                target_weight=5.0,
                notes="global",
                enabled=True,
                signal="CZEKAJ",
            )

            with patch(
                "app.api.internal.watchlist_service.get_items",
                return_value=[base],
            ):
                updated = api.watchlist_update_levels(
                    user_id=2,
                    market="GPW",
                    ticker="PZU",
                    values={
                        "buy1": 66.0,
                        "buy2": 63.0,
                        "buy3": 60.0,
                        "stop_loss": 55.0,
                        "take_profit": 88.0,
                        "notes": "sapcio2-private",
                    },
                )

            self.assertEqual(updated["buy1"], 66.0)
            self.assertEqual(updated["notes"], "sapcio2-private")

            user = conn.execute(
                """SELECT buy1,buy2,buy3,stop_loss,take_profit,notes
                   FROM user_watchlist_settings
                   WHERE user_id=2 AND watchlist_id=10"""
            ).fetchone()

            admin = conn.execute(
                """SELECT buy1,buy2,buy3,stop_loss,take_profit,notes
                   FROM user_watchlist_settings
                   WHERE user_id=1 AND watchlist_id=10"""
            ).fetchone()

            self.assertEqual(
                tuple(user),
                (66.0, 63.0, 60.0, 55.0, 88.0, "sapcio2-private"),
            )
            self.assertEqual(
                tuple(admin),
                (67.5, 65.0, 62.0, 58.0, 90.0, "admin-private"),
            )
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
