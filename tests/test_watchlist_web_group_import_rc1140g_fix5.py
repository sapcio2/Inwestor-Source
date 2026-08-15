from __future__ import annotations
import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.api.internal import InwestorAPI
from app.database.db import init_schema
from app.database.migrations import _ensure_multi_user_data_ownership


class WatchlistWebGroupImportRC1140gFix5Tests(unittest.TestCase):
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
                id,ticker,name,market,currency,group_name,
                sector,index_name,enabled,notes
            ) VALUES(
                10,'AAA','Alpha','GPW','PLN','WIG20',
                '','WIG20',1,''
            )"""
        )
        conn.execute(
            """INSERT INTO watchlist(
                id,ticker,name,market,currency,group_name,
                sector,index_name,enabled,notes
            ) VALUES(
                11,'BBB','Beta','GPW','PLN','WIG20',
                '','WIG20',1,''
            )"""
        )

        # Prywatna wartość administratora, której import innego użytkownika
        # nie może nadpisać.
        conn.execute(
            """INSERT INTO user_watchlist_settings(
                user_id,watchlist_id,enabled,group_name,
                fair_value_source,notes
            ) VALUES(
                1,10,1,'WIG20','','admin-private'
            )"""
        )
        conn.commit()
        return conn

    @staticmethod
    def _admin_state(conn):
        rows = conn.execute(
            """
            SELECT watchlist_id,enabled,group_name,buy1,buy2,buy3,
                   fair_value,fair_value_source,stop_loss,take_profit,
                   target_weight,notes
            FROM user_watchlist_settings
            WHERE user_id=1
            ORDER BY watchlist_id
            """
        ).fetchall()
        return [tuple(row) for row in rows]

    def test_import_group_assigns_current_user_without_mutating_admin(self):
        conn = self._conn()
        try:
            # Konstruktor może legalnie wykonać migrację legacy -> ADMIN.
            # To jest stan bazowy, który import user_id=2 ma pozostawić bez zmian.
            api = InwestorAPI(conn)
            admin_before = self._admin_state(conn)

            with patch(
                "app.api.internal.watchlist_service.import_group",
                return_value=SimpleNamespace(),
            ):
                result = api.watchlist_import_group(
                    user_id=2,
                    group_name="WIG20",
                )

            admin_after = self._admin_state(conn)
            user_rows = conn.execute(
                """
                SELECT watchlist_id
                FROM user_watchlist_settings
                WHERE user_id=2
                ORDER BY watchlist_id
                """
            ).fetchall()

            self.assertEqual(result["added"], 2)
            self.assertEqual(
                [row["watchlist_id"] for row in user_rows],
                [10, 11],
            )
            self.assertEqual(admin_after, admin_before)

            admin_private = conn.execute(
                """
                SELECT notes
                FROM user_watchlist_settings
                WHERE user_id=1 AND watchlist_id=10
                """
            ).fetchone()
            self.assertEqual(admin_private["notes"], "admin-private")
        finally:
            conn.close()

    def test_import_is_idempotent(self):
        conn = self._conn()
        try:
            api = InwestorAPI(conn)
            with patch(
                "app.api.internal.watchlist_service.import_group",
                return_value=SimpleNamespace(),
            ):
                first = api.watchlist_import_group(
                    user_id=2,
                    group_name="WIG20",
                )
                second = api.watchlist_import_group(
                    user_id=2,
                    group_name="WIG20",
                )

            self.assertEqual(first["added"], 2)
            self.assertEqual(second["added"], 0)
            self.assertEqual(second["total"], 2)
        finally:
            conn.close()

    def test_frontend_and_routes_expose_import(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/watchlist.js").read_text(encoding="utf-8")
        route = Path("app/backend/routes/watchlist.py").read_text(encoding="utf-8")

        self.assertIn('id="watchlist-import-group"', html)
        self.assertIn('id="watchlist-import-group-button"', html)
        self.assertIn("loadImportGroups", js)
        self.assertIn("async importGroup", js)
        self.assertIn('"/groups/{group_name}/import"', route)
        self.assertIn('"/groups"', route)


if __name__ == "__main__":
    unittest.main()
