from __future__ import annotations

import sqlite3
import unittest

from app.database.migrations import migrate


class WatchlistMigrationCompatibilityRC160dTests(unittest.TestCase):
    def test_minimal_watchlist_without_id_is_rebuilt(self) -> None:
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        connection.execute(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            )
            """
        )
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at, description) VALUES(401, '', '')"
        )
        connection.execute(
            "CREATE TABLE watchlist(ticker TEXT, market TEXT, group_name TEXT DEFAULT '')"
        )
        connection.execute(
            "INSERT INTO watchlist(ticker, market, group_name) VALUES('aaa', 'gpw', 'TEST')"
        )
        connection.execute("CREATE TABLE quotes(ticker TEXT PRIMARY KEY, price REAL)")
        connection.execute("INSERT INTO quotes VALUES('AAA', 10.0)")

        migrate(connection)

        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(watchlist)").fetchall()
        }
        self.assertIn("id", columns)
        self.assertIn("fair_value", columns)
        self.assertIn("sector", columns)
        row = connection.execute(
            "SELECT ticker, market, group_name, enabled FROM watchlist"
        ).fetchone()
        self.assertEqual(dict(row), {
            "ticker": "AAA",
            "market": "GPW",
            "group_name": "TEST",
            "enabled": 1,
        })
        connection.close()


if __name__ == "__main__":
    unittest.main()
