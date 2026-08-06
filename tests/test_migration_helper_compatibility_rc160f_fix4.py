import sqlite3
import unittest

from app.database.migrations import migrate


class MigrationHelperCompatibilityRC160fFix4Tests(unittest.TestCase):
    def test_migrate_accepts_default_tuple_rows(self):
        connection = sqlite3.connect(":memory:")
        try:
            self.assertEqual(migrate(connection), 407)
        finally:
            connection.close()

    def test_migrate_accepts_sqlite_row_factory(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        try:
            self.assertEqual(migrate(connection), 407)
        finally:
            connection.close()

    def test_minimal_instruments_schema_is_introspected_by_existing_helper(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.executescript(
                """
                CREATE TABLE instruments (ticker TEXT);
                INSERT INTO instruments(ticker) VALUES (' aaa ');
                """
            )
            self.assertEqual(migrate(connection), 407)
            row = connection.execute(
                "SELECT market,ticker,source FROM market_intelligence_universe"
            ).fetchone()
            self.assertEqual(row, ("GPW", "AAA", "INSTRUMENTS"))
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
