import sqlite3
import unittest

from app.database.db import init_schema
from app.database.migrations import TARGET_SCHEMA_VERSION, migrate


class IdentityMigrationTests(unittest.TestCase):
    def test_target_schema_version(self):
        self.assertEqual(TARGET_SCHEMA_VERSION, 408)

    def test_fresh_schema_contains_auth_tables(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)
        init_schema(connection)
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        self.assertIn("auth_users", tables)
        self.assertIn("auth_sessions", tables)

    def test_migration_407_adds_auth_tables(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)
        init_schema(connection)
        # HA4 adds migration 408. Rebuild the fixture as a true pre-407
        # database so migrate() must execute both 407 (users/sessions)
        # and 408 (API tokens).
        connection.execute("DELETE FROM schema_migrations WHERE version >= 407")
        connection.execute("DROP TABLE auth_api_tokens")
        connection.execute("DROP TABLE auth_sessions")
        connection.execute("DROP TABLE auth_users")
        connection.commit()
        self.assertEqual(migrate(connection), 408)
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        self.assertIn("auth_users", tables)
        self.assertIn("auth_sessions", tables)
        self.assertIn("auth_api_tokens", tables)

    def test_role_constraint_is_enforced(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        self.addCleanup(connection.close)
        init_schema(connection)
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO auth_users(
                    username, display_name, password_hash, role,
                    enabled, must_change_password,
                    created_at, updated_at, last_login_at
                )
                VALUES('bad','Bad','hash','OWNER',1,1,'','','')
                """
            )


if __name__ == "__main__":
    unittest.main()
