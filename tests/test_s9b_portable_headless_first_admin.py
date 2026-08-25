from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

import app.backend.routes.first_admin as first_admin_route
from app.backend.routes.first_admin import FirstAdminCreateRequest
from app.database.migrations import migrate


class S9bPortableHeadlessFirstAdminTests(unittest.TestCase):
    def _database(self, root: Path) -> Path:
        path = root / "inwestor.db"
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        migrate(connection)
        connection.close()
        return path

    @staticmethod
    def _connect_factory(path: Path):
        def _connect():
            connection = sqlite3.connect(path)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            return connection
        return _connect

    def test_first_admin_bootstrap_is_one_time_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = self._database(Path(tmp))
            with (
                patch.object(first_admin_route, "connect", self._connect_factory(db)),
                patch.object(first_admin_route, "init_schema", lambda connection: migrate(connection)),
            ):
                self.assertTrue(first_admin_route.bootstrap_status().required)

                created = first_admin_route.bootstrap_admin(
                    FirstAdminCreateRequest(
                        username="webadmin",
                        display_name="Web Administrator",
                        password="BardzoMocneHaslo123!",
                    )
                )
                self.assertEqual(created.status, "created")
                self.assertFalse(first_admin_route.bootstrap_status().required)

                with self.assertRaises(HTTPException) as raised:
                    first_admin_route.bootstrap_admin(
                        FirstAdminCreateRequest(
                            username="secondadmin",
                            display_name="Second",
                            password="BardzoMocneHaslo456!",
                        )
                    )
                self.assertEqual(raised.exception.status_code, 409)

                connection = sqlite3.connect(db)
                row = connection.execute(
                    "SELECT username,role,enabled,must_change_password FROM auth_users"
                ).fetchone()
                connection.close()
                self.assertEqual(row, ("webadmin", "ADMIN", 1, 0))

    def test_web_contract_contains_first_admin_gate(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        app_js = Path("app/frontend/app.js").read_text(encoding="utf-8")
        module = Path("app/frontend/first_admin_web.js").read_text(encoding="utf-8")
        self.assertIn('id="first-admin-overlay"', index)
        self.assertIn('id="first-admin-form"', index)
        self.assertIn('id="first-admin-password-confirm"', index)
        self.assertIn('import { ensureWebFirstAdmin } from "./first_admin_web.js";', app_js)
        self.assertIn("await ensureWebFirstAdmin();", app_js)
        self.assertIn("/api/v1/auth/bootstrap-status", module)
        self.assertIn("/api/v1/auth/bootstrap-admin", module)

    def test_systemd_default_is_portable(self):
        from app.services.systemd_backend_service import render_systemd_backend_service
        unit = render_systemd_backend_service()
        self.assertIn("User=inwestor", unit)
        self.assertIn("Environment=HOME=/var/lib/inwestor", unit)
        self.assertNotIn("User=sapcio2", unit)

    def test_deb_creates_service_identity_before_systemd_enable(self):
        source = Path("app/services/debian_package_builder.py").read_text(encoding="utf-8")
        self.assertIn("groupadd --system inwestor", source)
        self.assertIn("useradd --system", source)
        self.assertIn("--home-dir /var/lib/inwestor", source)
        self.assertIn("install -d -o inwestor -g inwestor", source)
        self.assertLess(
            source.index("useradd --system"),
            source.index("systemctl enable inwestor-backend.service"),
        )


if __name__ == "__main__":
    unittest.main()
