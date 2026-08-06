import sqlite3
import unittest
from app.database.migrations import migrate


class MigrationSettingsBootstrapRC160dTests(unittest.TestCase):
    def test_missing_settings_tables_are_bootstrapped(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        try:
            connection.executescript("""
                CREATE TABLE quotes(ticker TEXT, price REAL);
                INSERT INTO quotes VALUES('AAA', 10.0);
                CREATE TABLE watchlist(ticker TEXT, market TEXT);
                INSERT INTO watchlist VALUES('AAA', 'GPW');
            """)
            migrate(connection)
            for table in ("automation_settings", "analytics_settings", "valuation_settings"):
                row = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone()
                self.assertIsNotNone(row, table)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
