from __future__ import annotations

import sqlite3
from pathlib import Path
import unittest
from unittest.mock import patch

from app.core.services.identity import IdentityService, UserRole
from app.database.db import init_schema
from app.ui.first_admin_bootstrap import needs_first_admin


class S4eFirstRunAdminBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        init_schema(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_empty_database_requires_first_admin(self):
        self.assertTrue(needs_first_admin(self.connection))

    def test_existing_user_disables_first_run_bootstrap(self):
        IdentityService(self.connection).create_user(
            username="admin",
            password="Administrator123",
            display_name="Administrator",
            role=UserRole.ADMIN,
            enabled=True,
            must_change_password=False,
        )
        self.assertFalse(needs_first_admin(self.connection))

    def test_any_existing_user_blocks_bootstrap_second_account(self):
        IdentityService(self.connection).create_user(
            username="reader",
            password="CzytelnikHaslo123",
            display_name="Reader",
            role=UserRole.READONLY,
            enabled=True,
            must_change_password=False,
        )
        self.assertFalse(needs_first_admin(self.connection))

    def test_bootstrap_admin_contract_uses_identity_service(self):
        source = Path(
            "app/ui/first_admin_bootstrap.py"
        ).read_text(encoding="utf-8")
        self.assertIn("IdentityService(connection).create_user(", source)
        self.assertIn("role=UserRole.ADMIN", source)
        self.assertIn("must_change_password=False", source)
        self.assertIn("if not needs_first_admin(connection):", source)

    def test_startup_runs_first_admin_before_backend(self):
        source = Path(
            "app/startup_launcher.py"
        ).read_text(encoding="utf-8")
        first_admin = source.index("if not ensure_first_admin():")
        backend = source.index("backend_process, backend_log = _start_backend()")
        self.assertLess(first_admin, backend)

    def test_startup_cancel_does_not_start_backend(self):
        from app import startup_launcher

        with (
            patch.object(startup_launcher, "ensure_user_directories"),
            patch.object(startup_launcher, "ensure_first_admin", return_value=False),
            patch.object(startup_launcher, "_start_backend") as backend,
            patch.object(startup_launcher, "run_app") as run_app,
        ):
            result = startup_launcher.main()

        self.assertEqual(result, 0)
        backend.assert_not_called()
        run_app.assert_not_called()

    def test_existing_install_continues_normally(self):
        from app import startup_launcher

        with (
            patch.object(startup_launcher, "ensure_user_directories"),
            patch.object(startup_launcher, "ensure_first_admin", return_value=True),
            patch.object(
                startup_launcher,
                "_start_backend",
                return_value=(None, None),
            ) as backend,
            patch.object(startup_launcher, "_stop_backend"),
            patch.object(startup_launcher, "register_builtin_plugins"),
            patch.object(startup_launcher, "run_app") as run_app,
        ):
            result = startup_launcher.main()

        self.assertEqual(result, 0)
        backend.assert_called_once_with()
        run_app.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
