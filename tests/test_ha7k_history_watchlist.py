from __future__ import annotations

import sqlite3
import unittest
from types import SimpleNamespace

from app.backend.routes.home_assistant import home_assistant_price_history


class FakeAPI:
    def __init__(self):
        self.connection = sqlite3.connect(':memory:')
        self.connection.execute('CREATE TABLE instrument_price_history(market TEXT,ticker TEXT,price_date TEXT,close_price REAL)')
        self.connection.executemany(
            'INSERT INTO instrument_price_history VALUES(?,?,?,?)',
            [
                ('GPW', 'ALE.PL', '2026-09-01', 36.0),
                ('GPW', 'ALE.PL', '2026-09-02', 36.4),
                ('GPW', 'ALE.PL', '2026-09-03', 36.5),
            ],
        )

    def home_assistant_source_user_id(self, reader_user_id: int):
        return 2

    def portfolio_summary(self, *, user_id: int):
        return {'positions': []}

    def watchlist_items(self, *, enabled_only=True, user_id=None):
        return [{
            'ticker': 'ALE.PL', 'name': 'Allegro', 'market': 'GPW',
            'currency': 'PLN', 'enabled': True,
        }]


class HA7kHistoryWatchlistTests(unittest.TestCase):
    def test_watchlist_instrument_can_read_local_history(self):
        payload = home_assistant_price_history(
            ticker='ALE.PL', market='GPW', period='1m',
            identity=SimpleNamespace(user={'id': 4}), api=FakeAPI(),
        )
        self.assertEqual(payload['ticker'], 'ALE.PL')
        self.assertEqual(payload['market'], 'GPW')
        self.assertEqual(payload['name'], 'Allegro')
        self.assertEqual(payload['count'], 3)
        self.assertEqual(payload['items'][-1], {'date': '2026-09-03', 'close': 36.5})


if __name__ == '__main__':
    unittest.main()
