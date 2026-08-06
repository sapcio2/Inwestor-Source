from __future__ import annotations

import sqlite3
import unittest

from app.database.migrations import TARGET_SCHEMA_VERSION, migrate


class MigrationRefactorRC160dTests(unittest.TestCase):
    def _connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        return connection

    def test_empty_database_reaches_target_schema(self) -> None:
        connection = self._connection()
        try:
            self.assertEqual(migrate(connection), TARGET_SCHEMA_VERSION)
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            for required in (
                "schema_migrations",
                "quotes",
                "watchlist",
                "automation_settings",
                "analytics_settings",
                "valuation_settings",
                "capital_settings",
                "auth_users",
                "auth_sessions",
            ):
                self.assertIn(required, tables)
        finally:
            connection.close()

    def test_second_run_is_idempotent(self) -> None:
        connection = self._connection()
        try:
            first = migrate(connection)
            second = migrate(connection)
            self.assertEqual(first, TARGET_SCHEMA_VERSION)
            self.assertEqual(second, TARGET_SCHEMA_VERSION)
            count = connection.execute(
                "SELECT COUNT(*) FROM schema_migrations"
            ).fetchone()[0]
            self.assertGreater(count, 0)
        finally:
            connection.close()

    def test_partially_migrated_database_preserves_rows(self) -> None:
        connection = self._connection()
        try:
            connection.executescript(
                """
                CREATE TABLE schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT ''
                );
                INSERT INTO schema_migrations VALUES(401, '', 'legacy');
                CREATE TABLE quotes(ticker TEXT PRIMARY KEY, price REAL);
                INSERT INTO quotes VALUES('AAA', 12.5);
                CREATE TABLE watchlist(ticker TEXT, market TEXT, group_name TEXT);
                INSERT INTO watchlist VALUES('aaa', 'gpw', 'TEST');
                """
            )
            self.assertEqual(migrate(connection), TARGET_SCHEMA_VERSION)
            quote = connection.execute(
                "SELECT ticker, price FROM quotes WHERE ticker='AAA'"
            ).fetchone()
            item = connection.execute(
                "SELECT ticker, market, group_name FROM watchlist"
            ).fetchone()
            self.assertEqual(dict(quote), {"ticker": "AAA", "price": 12.5})
            self.assertEqual(
                dict(item),
                {"ticker": "AAA", "market": "GPW", "group_name": "TEST"},
            )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
