import sqlite3
import unittest

from app.services.historical_price_auto_sync import historical_price_targets


class HistoricalPriceSchemaCompatibilityFix2RC1170eTests(unittest.TestCase):
    def _legacy_db(self):
        conn = sqlite3.connect(':memory:')
        conn.executescript(
            """
            CREATE TABLE instruments(
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL
            );
            CREATE TABLE trades(
                id INTEGER PRIMARY KEY,
                side TEXT NOT NULL,
                ticker TEXT NOT NULL,
                quantity REAL NOT NULL
            );
            CREATE TABLE trade_owners(
                trade_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL
            );
            CREATE TABLE watchlist(
                id INTEGER PRIMARY KEY,
                ticker TEXT NOT NULL,
                market TEXT NOT NULL
            );
            CREATE TABLE user_watchlist_settings(
                user_id INTEGER NOT NULL,
                watchlist_id INTEGER NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY(user_id,watchlist_id)
            );
            INSERT INTO instruments VALUES('PZU','PZU.PL','PZU','GPW','PLN');
            """
        )
        return conn

    def test_legacy_watchlist_without_group_columns_is_safe(self):
        conn = self._legacy_db()
        try:
            conn.execute("INSERT INTO watchlist VALUES(1,'PZU','GPW')")
            conn.execute("INSERT INTO user_watchlist_settings VALUES(1,1,1)")
            conn.commit()
            self.assertEqual(
                historical_price_targets(conn),
                [{'market': 'GPW', 'ticker': 'PZU', 'sources': ['WATCHLIST']}],
            )
        finally:
            conn.close()

    def test_portfolio_still_works_on_legacy_watchlist_schema(self):
        conn = self._legacy_db()
        try:
            conn.execute("INSERT INTO trades VALUES(1,'BUY','PZU',10)")
            conn.execute("INSERT INTO trade_owners VALUES(1,7)")
            conn.commit()
            result = historical_price_targets(conn)
            self.assertEqual(result[0]['ticker'], 'PZU')
            self.assertEqual(result[0]['sources'], ['PORTFOLIO'])
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()
