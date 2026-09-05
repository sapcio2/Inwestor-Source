from pathlib import Path
import unittest

from app.backend.routes.home_assistant import _ha_favorite_watchlist_items


class _Api:
    def __init__(self, items):
        self.items = items
        self.calls = []

    def watchlist_items(self, *, enabled_only=True, user_id=None):
        self.calls.append((enabled_only, user_id))
        return list(self.items)


class HA7nFavoritesTests(unittest.TestCase):
    def test_only_ulubione_are_shared(self):
        api = _Api([
            {'ticker': 'XTB', 'market': 'GPW', 'group_name': 'Ulubione'},
            {'ticker': 'AAA', 'market': 'GPW', 'group_name': 'WIG20'},
            {'ticker': 'MSFT', 'market': 'USA', 'group_name': ' ulubione '},
            {'ticker': 'NOPE', 'market': 'USA', 'group_name': ''},
        ])
        result = _ha_favorite_watchlist_items(api, 1)
        self.assertEqual([item['ticker'] for item in result], ['XTB', 'MSFT'])
        self.assertEqual(api.calls, [(True, 1)])

    def test_backend_watchlist_and_history_use_favorites_helper(self):
        source = Path('app/backend/routes/home_assistant.py').read_text()
        self.assertIn('_ha_favorite_watchlist_items(api, int(source_user_id))', source)
        self.assertGreaterEqual(
            source.count('_ha_favorite_watchlist_items(api, int(source_user_id))'),
            2,
        )
        self.assertIn('casefold() == "ulubione"', source)

    def test_ha_coordinator_normalizes_market_suffix_aliases(self):
        source = Path.home().joinpath('Pobrane', 'HA7n', 'HA7n', 'coordinator.py')
        if not source.exists():
            self.skipTest('package coordinator.py not present in expected extracted location')
        text = source.read_text()
        self.assertIn('ticker.endswith(".PL")', text)
        self.assertIn('ticker.endswith(".US")', text)
        self.assertIn('_canonical_instrument_key(item)', text)


if __name__ == '__main__':
    unittest.main()
