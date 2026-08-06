import sqlite3
import unittest

from app.database.migrations import migrate


class MarketIntelligenceUniverseMigrationFix3Tests(unittest.TestCase):
    def test_empty_database_bootstraps_universe_without_instruments(self):
        connection = sqlite3.connect(":memory:")
        try:
            migrate(connection)
            table = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='market_intelligence_universe'"
            ).fetchone()
            self.assertIsNotNone(table)
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM market_intelligence_universe").fetchone()[0],
                0,
            )
        finally:
            connection.close()

    def test_minimal_instruments_table_is_imported_safely(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.executescript(
                """
                CREATE TABLE instruments (ticker TEXT);
                INSERT INTO instruments(ticker) VALUES (' aaa ');
                """
            )
            migrate(connection)
            row = connection.execute(
                "SELECT market,ticker,name,currency,provider_ticker,source "
                "FROM market_intelligence_universe"
            ).fetchone()
            self.assertEqual(row, ("GPW", "AAA", "", "", "", "INSTRUMENTS"))
        finally:
            connection.close()

    def test_second_migration_run_does_not_duplicate_universe(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.executescript(
                """
                CREATE TABLE instruments (
                    ticker TEXT, market TEXT, name TEXT,
                    currency TEXT, ticker_full TEXT
                );
                INSERT INTO instruments VALUES ('AAA','GPW','Alpha','PLN','AAA.WA');
                """
            )
            migrate(connection)
            migrate(connection)
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM market_intelligence_universe").fetchone()[0],
                1,
            )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
