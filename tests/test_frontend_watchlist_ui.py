from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

class FakeAPI:
    def close(self): pass

class FrontendWatchlistUiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(settings=BackendSettings(auth_required=False), api_factory=FakeAPI, initialize_runtime=False)

    def test_index_contains_watchlist_view_filters_and_table(self):
        with TestClient(self.app) as client: response = client.get("/")
        self.assertEqual(response.status_code, 200)
        for element_id in (
            "watchlist-view", "watchlist-search", "watchlist-market-filter",
            "watchlist-group-filter", "watchlist-sector-filter", "watchlist-index-filter",
            "watchlist-signal-filter", "watchlist-items-body", "watchlist-count",
        ):
            self.assertIn(f'id="{element_id}"', response.text)
        self.assertIn('data-view-target="watchlist-view"', response.text)
        self.assertIn("Watchlista 2.0", response.text)

    def test_watchlist_module_is_available(self):
        with TestClient(self.app) as client: response = client.get("/static/watchlist.js")
        self.assertEqual(response.status_code, 200)
        for token in ("class WatchlistView", "filteredItems()", "changeSort(key)", "clearFilters()", "signalClass(signal)"):
            self.assertIn(token, response.text)

    def test_api_exports_watchlist_requests(self):
        with TestClient(self.app) as client: response = client.get("/static/api.js")
        self.assertIn('/api/v1/watchlist?status=enabled', response.text)
        self.assertIn('/api/v1/watchlist/filters', response.text)
        self.assertIn("getWatchlist", response.text)
        self.assertIn("getWatchlistFilters", response.text)

    def test_app_loads_and_renders_watchlist(self):
        with TestClient(self.app) as client: response = client.get("/static/app.js")
        self.assertIn('from "./watchlist.js"', response.text)
        self.assertIn("getWatchlist()", response.text)
        self.assertIn("getWatchlistFilters()", response.text)
        self.assertIn("watchlistView.setData", response.text)
        self.assertIn("activateView(targetId)", response.text)

    def test_styles_include_watchlist_layout(self):
        with TestClient(self.app) as client: response = client.get("/static/styles.css")
        for token in (".view-tabs", ".watchlist-toolbar", ".watchlist-table", ".signal-badge", ".watchlist-summary-grid"):
            self.assertIn(token, response.text)
