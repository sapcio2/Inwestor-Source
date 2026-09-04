from __future__ import annotations

import unittest
from types import SimpleNamespace

from fastapi import HTTPException

from app.backend.routes.home_assistant import home_assistant_watchlist


class FakeAPI:
    def home_assistant_source_user_id(self, reader_user_id: int):
        self.reader = reader_user_id
        return 2

    def watchlist_items(self, *, enabled_only=True, user_id=None):
        self.enabled_only = enabled_only
        self.user_id = user_id
        return [
            {
                'id': 10,
                'ticker': 'ALE.PL',
                'name': 'Allegro',
                'market': 'GPW',
                'currency': 'PLN',
                'current_price': 36.5,
                'sector': 'Consumer',
                'quote_time': '2026-09-04T15:00:00',
                'buy1': 34.0,
                'buy2': 32.0,
                'buy3': 30.0,
                'fair_value': 44.0,
                'stop_loss': 29.0,
                'take_profit': 45.0,
                'target_weight': 5.0,
                'notes': 'SECRET',
                'enabled': True,
            }
        ]


class HA7kWatchlistApiTests(unittest.TestCase):
    def test_safe_scoped_watchlist_contract(self):
        api = FakeAPI()
        identity = SimpleNamespace(user={'id': 4})
        payload = home_assistant_watchlist(identity=identity, api=api).model_dump()
        self.assertEqual(payload['foundation'], 'HA7k')
        self.assertTrue(payload['read_only'])
        self.assertEqual(payload['reader_user_id'], 4)
        self.assertEqual(payload['source_user_id'], 2)
        self.assertTrue(api.enabled_only)
        self.assertEqual(api.user_id, 2)
        self.assertEqual(len(payload['items']), 1)
        item = payload['items'][0]
        self.assertEqual(set(item), {
            'ticker', 'name', 'market', 'currency', 'current_price', 'sector', 'quote_time'
        })
        serialized = repr(payload)
        for secret in ('buy1', 'buy2', 'buy3', 'fair_value', 'stop_loss', 'take_profit', 'target_weight', 'notes', 'SECRET'):
            self.assertNotIn(secret, serialized)

    def test_missing_grant_is_forbidden(self):
        class NoGrant(FakeAPI):
            def home_assistant_source_user_id(self, reader_user_id: int):
                return None
        with self.assertRaises(HTTPException) as ctx:
            home_assistant_watchlist(identity=SimpleNamespace(user={'id': 4}), api=NoGrant())
        self.assertEqual(ctx.exception.status_code, 403)


if __name__ == '__main__':
    unittest.main()
