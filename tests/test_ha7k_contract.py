from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class HA7kContractTests(unittest.TestCase):
    def test_route_and_schema_are_present(self):
        route = (ROOT / 'app/backend/routes/home_assistant.py').read_text(encoding='utf-8')
        schemas = (ROOT / 'app/backend/schemas.py').read_text(encoding='utf-8')
        self.assertIn('"/watchlist"', route)
        self.assertIn('operation_id="home_assistant.watchlist"', route)
        self.assertIn('api.watchlist_items(enabled_only=True, user_id=int(source_user_id))', route)
        self.assertIn('class HomeAssistantWatchlistItem(StrictModel):', schemas)
        self.assertIn('class HomeAssistantWatchlistResponse(StrictModel):', schemas)

    def test_history_authorizes_watchlist_fallback(self):
        route = (ROOT / 'app/backend/routes/home_assistant.py').read_text(encoding='utf-8')
        self.assertIn('def _ha_history_find_watchlist_instrument', route)
        self.assertIn('portfolio or watchlist', route)
        self.assertIn('except HTTPException as exc:', route)
        self.assertNotIn(
            'if connection is None:\n        from fastapi import HTTPException',
            route,
        )

    def test_auto_sync_has_no_index_only_gate(self):
        src = (ROOT / 'app/services/historical_price_auto_sync.py').read_text(encoding='utf-8')
        self.assertIn('# HA7k — every enabled private Watchlist membership is a history target.', src)
        self.assertIn("IN ('GPW','USA')", src)
        self.assertIn('if "WATCHLIST" not in item["sources"]:', src)


if __name__ == '__main__':
    unittest.main()
