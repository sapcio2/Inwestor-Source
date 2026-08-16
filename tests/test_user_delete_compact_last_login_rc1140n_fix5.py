from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

from app.api.internal import InwestorAPI
from app.core.services.identity import IdentityError
from app.database.db import init_schema


class UserDeleteCompactLastLoginRC1140nFix5Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        init_schema(self.conn)
        self.api = InwestorAPI(self.conn, initialize_schema=False)

    def tearDown(self):
        self.conn.close()

    def _create(self, username, role="USER"):
        return self.api.identity.create_user(
            username=username,
            password="BezpieczneHaslo123!",
            display_name=username,
            role=role,
            enabled=True,
            must_change_password=False,
        )

    def test_delete_regular_user_removes_account(self):
        admin = self._create("adminfix5", "ADMIN")
        user = self._create("userfix5", "USER")
        deleted = self.api.auth_user_delete(user.id)
        self.assertEqual(deleted["id"], user.id)
        self.assertIsNone(
            self.conn.execute(
                "SELECT 1 FROM auth_users WHERE id=?", (user.id,)
            ).fetchone()
        )
        self.assertIsNotNone(
            self.conn.execute(
                "SELECT 1 FROM auth_users WHERE id=?", (admin.id,)
            ).fetchone()
        )

    def test_cannot_delete_last_active_admin(self):
        admin = self._create("onlyadminfix5", "ADMIN")
        with self.assertRaises(IdentityError):
            self.api.auth_user_delete(admin.id)
        self.assertIsNotNone(
            self.conn.execute(
                "SELECT 1 FROM auth_users WHERE id=?", (admin.id,)
            ).fetchone()
        )

    def test_delete_removes_session_dependency(self):
        self._create("adminsessionfix5", "ADMIN")
        user = self._create("usersessionfix5", "USER")
        created = self.api.identity.create_session(
            user.id, duration_hours=1, client_name="test"
        )
        self.assertIsNotNone(created.session.id)
        self.api.auth_user_delete(user.id)
        count = self.conn.execute(
            "SELECT COUNT(*) FROM auth_sessions WHERE user_id=?", (user.id,)
        ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_backend_contract_exposes_delete(self):
        route = Path("app/backend/routes/users.py").read_text(encoding="utf-8")
        protocol = Path("app/backend/dependencies.py").read_text(encoding="utf-8")
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn('operation_id="users.delete"', route)
        self.assertIn("api.auth_user_delete(user_id)", route)
        self.assertIn("Administrator nie może usunąć własnego konta.", route)
        self.assertIn("def auth_user_delete(", protocol)
        self.assertIn("def auth_user_delete(", internal)

    def test_frontend_has_delete_and_compact_time(self):
        api_js = Path("app/frontend/api.js").read_text(encoding="utf-8")
        users_js = Path("app/frontend/users.js").read_text(encoding="utf-8")
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn("export function deleteUser(userId)", api_js)
        self.assertIn('method: "DELETE"', api_js)
        self.assertIn('data-user-action="delete"', users_js)
        self.assertIn("window.confirm(", users_js)
        self.assertIn("formatLastLogin(value)", users_js)
        self.assertIn('timeZone: "Europe/Warsaw"', users_js)
        self.assertIn("formatter.formatToParts(parsed)", users_js)
        self.assertIn("`${parts.year}-${parts.month}-${parts.day} `", users_js)
        self.assertIn("`${parts.hour}:${parts.minute}:${parts.second}`", users_js)
        self.assertIn("user-last-login", users_js)
        self.assertIn(".users-table .button-danger", css)

    def test_delete_service_cleans_orphanable_owned_parent_contract(self):
        identity = Path("app/core/services/identity.py").read_text(encoding="utf-8")
        self.assertIn('("trade_owners", "trade_id", "trades")', identity)
        self.assertIn(
            '("cash_operation_owners", "cash_operation_id", "cash_operations")',
            identity,
        )
        self.assertIn(
            '("analytics_snapshot_owners", "analytics_snapshot_id", "analytics_snapshots")',
            identity,
        )
        self.assertIn("still_owned", identity)
        self.assertIn("DELETE FROM auth_users WHERE id=?", identity)


if __name__ == "__main__":
    unittest.main()
