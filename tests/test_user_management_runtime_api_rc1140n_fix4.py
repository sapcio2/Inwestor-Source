from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace

from app.api.internal import InwestorAPI


class UserManagementRuntimeAPIRC1140nFix4Tests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            """
            CREATE TABLE auth_users(
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL,
                enabled INTEGER NOT NULL,
                must_change_password INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_login_at TEXT NOT NULL
            )
            """
        )
        self.connection.executemany(
            """
            INSERT INTO auth_users(
                id,username,display_name,role,enabled,
                must_change_password,created_at,updated_at,last_login_at
            ) VALUES(?,?,?,?,?,?,?,?,?)
            """,
            [
                (
                    2, "sapcio2", "Sapcio2", "USER", 1, 0,
                    "2026-08-15T10:00:00", "2026-08-15T10:00:00", "",
                ),
                (
                    1, "webadmin", "Administrator Web", "ADMIN", 1, 0,
                    "2026-08-14T10:00:00", "2026-08-16T10:00:00",
                    "2026-08-16T12:00:00",
                ),
            ],
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_real_inwestor_api_exposes_auth_users_list(self):
        self.assertTrue(hasattr(InwestorAPI, "auth_users_list"))
        api_like = SimpleNamespace(connection=self.connection)
        rows = InwestorAPI.auth_users_list(api_like)

        self.assertEqual([row["id"] for row in rows], [1, 2])
        self.assertEqual(rows[0]["username"], "webadmin")
        self.assertEqual(rows[0]["display_name"], "Administrator Web")
        self.assertEqual(rows[0]["role"], "ADMIN")
        self.assertEqual(rows[1]["username"], "sapcio2")

    def test_runtime_method_returns_route_contract_fields(self):
        api_like = SimpleNamespace(connection=self.connection)
        rows = InwestorAPI.auth_users_list(api_like)

        expected = {
            "id",
            "username",
            "display_name",
            "role",
            "enabled",
            "must_change_password",
            "created_at",
            "updated_at",
            "last_login_at",
        }
        self.assertEqual(set(rows[0]), expected)
        self.assertEqual(set(rows[1]), expected)

    def test_users_route_uses_real_contract_method_name(self):
        route = Path("app/backend/routes/users.py").read_text(encoding="utf-8")
        dependencies = Path("app/backend/dependencies.py").read_text(encoding="utf-8")
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")

        self.assertIn("api.auth_users_list()", route)
        self.assertIn("def auth_users_list(", dependencies)
        self.assertIn("def auth_users_list(", internal)

    def test_runtime_method_is_not_fakeapi_only(self):
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = internal.index("    def auth_users_list(")
        section = internal[start:start + 700]
        self.assertIn("FROM auth_users", section)
        self.assertIn("ORDER BY id", section)
        self.assertIn("return [dict(row) for row in rows]", section)


if __name__ == "__main__":
    unittest.main()
