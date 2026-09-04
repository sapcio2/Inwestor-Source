from __future__ import annotations

import sqlite3
import unittest

from app.services.historical_price_auto_sync import historical_price_targets


class HistoricalPriceUniverseFix1RC1170eTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            '''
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
                market TEXT NOT NULL,
                group_name TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE user_watchlist_settings(
                user_id INTEGER NOT NULL,
                watchlist_id INTEGER NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                group_name TEXT NOT NULL DEFAULT '',
                PRIMARY KEY(user_id,watchlist_id)
            );
            '''
        )
        self.db.executemany(
            'INSERT INTO instruments(ticker,ticker_full,name,market,currency) VALUES(?,?,?,?,?)',
            [
                ('PZU', 'PZU.PL', 'PZU', 'GPW', 'PLN'),
                ('DNP', 'DNP.PL', 'Dino', 'GPW', 'PLN'),
                ('NVDA', 'NVDA.US', 'Nvidia', 'USA', 'USD'),
                ('MSFT', 'MSFT.US', 'Microsoft', 'USA', 'USD'),
            ],
        )
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_portfolio_targets_are_kept_regardless_of_index_group(self):
        self.db.execute("INSERT INTO trades(id,side,ticker,quantity) VALUES(1,'BUY','NVDA',2)")
        self.db.execute('INSERT INTO trade_owners(trade_id,user_id) VALUES(1,7)')
        self.db.commit()
        targets = historical_price_targets(self.db)
        self.assertEqual(
            [(x['market'], x['ticker'], x['sources']) for x in targets],
            [('USA', 'NVDA', ['PORTFOLIO'])],
        )

    def test_enabled_wig20_and_mwig40_memberships_are_added(self):
        self.db.executemany(
            'INSERT INTO watchlist(id,ticker,market,group_name) VALUES(?,?,?,?)',
            [(10, 'PZU', 'GPW', 'WIG20'), (11, 'DNP', 'GPW', 'mWIG40')],
        )
        self.db.executemany(
            'INSERT INTO user_watchlist_settings(user_id,watchlist_id,enabled,group_name) VALUES(?,?,?,?)',
            [(1, 10, 1, 'WIG20'), (2, 11, 1, 'mWIG40')],
        )
        self.db.commit()
        targets = historical_price_targets(self.db)
        self.assertEqual(
            [(x['market'], x['ticker'], x['sources']) for x in targets],
            [('GPW', 'DNP', ['WATCHLIST']), ('GPW', 'PZU', ['WATCHLIST'])],
        )

    def test_other_groups_and_disabled_rows_are_excluded(self):
        self.db.executemany(
            'INSERT INTO watchlist(id,ticker,market,group_name) VALUES(?,?,?,?)',
            [(10, 'PZU', 'GPW', 'sWIG80'), (11, 'NVDA', 'USA', 'S&P500'), (12, 'DNP', 'GPW', 'WIG20')],
        )
        self.db.executemany(
            'INSERT INTO user_watchlist_settings(user_id,watchlist_id,enabled,group_name) VALUES(?,?,?,?)',
            [(1, 10, 1, 'sWIG80'), (1, 11, 1, 'S&P500'), (1, 12, 0, 'WIG20')],
        )
        self.db.commit()
        self.assertEqual(
            historical_price_targets(self.db),
            [
                {'market': 'GPW', 'ticker': 'PZU', 'sources': ['WATCHLIST']},
                {'market': 'USA', 'ticker': 'NVDA', 'sources': ['WATCHLIST']},
            ],
        )

    def test_empty_private_group_falls_back_to_catalogue_group(self):
        self.db.execute("INSERT INTO watchlist(id,ticker,market,group_name) VALUES(10,'PZU','GPW','WIG20')")
        self.db.execute("INSERT INTO user_watchlist_settings(user_id,watchlist_id,enabled,group_name) VALUES(1,10,1,'')")
        self.db.commit()
        targets = historical_price_targets(self.db)
        self.assertEqual(targets[0]['sources'], ['WATCHLIST'])


if __name__ == '__main__':
    unittest.main()
