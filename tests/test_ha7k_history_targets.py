from __future__ import annotations

import sqlite3
import unittest

from app.services.historical_price_auto_sync import historical_price_targets


class HA7kHistoryTargetsTests(unittest.TestCase):
    def test_all_enabled_private_watchlist_items_are_targets(self):
        con = sqlite3.connect(':memory:')
        con.execute('CREATE TABLE watchlist(id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, group_name TEXT)')
        con.execute('CREATE TABLE user_watchlist_settings(user_id INTEGER, watchlist_id INTEGER, enabled INTEGER, group_name TEXT, PRIMARY KEY(user_id,watchlist_id))')
        con.executemany('INSERT INTO watchlist(id,market,ticker,group_name) VALUES(?,?,?,?)', [
            (1, 'GPW', 'ALE.PL', 'MOJE'),
            (2, 'USA', 'NVDA.US', 'TECH'),
            (3, 'GPW', 'IGNORED.PL', 'MOJE'),
        ])
        con.executemany('INSERT INTO user_watchlist_settings(user_id,watchlist_id,enabled,group_name) VALUES(?,?,?,?)', [
            (2, 1, 1, 'MOJE'),
            (2, 2, 1, 'TECH'),
            (2, 3, 0, 'MOJE'),
        ])
        targets = historical_price_targets(con)
        by_key = {(x['market'], x['ticker']): x for x in targets}
        self.assertIn(('GPW', 'ALE.PL'), by_key)
        self.assertIn(('USA', 'NVDA.US'), by_key)
        self.assertNotIn(('GPW', 'IGNORED.PL'), by_key)
        self.assertIn('WATCHLIST', by_key[('GPW', 'ALE.PL')]['sources'])
        self.assertIn('WATCHLIST', by_key[('USA', 'NVDA.US')]['sources'])


if __name__ == '__main__':
    unittest.main()
