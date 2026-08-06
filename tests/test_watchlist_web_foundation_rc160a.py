from __future__ import annotations

import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def watchlist_items(self, *, enabled_only=True):
        return [{
            "id": 1, "ticker": "ALE", "name": "Allegro", "market": "GPW",
            "currency": "PLN", "group_name": "WIG20", "sector": "Handel",
            "index_name": "WIG20", "current_price": 40.0, "quote_time": "2026-08-06",
            "buy1": 38.0, "buy2": None, "buy3": None, "fair_value": 50.0,
            "fair_value_source": "MANUAL", "margin_of_safety_pct": 20.0,
            "upside_pct": 25.0, "valuation_confidence": 80,
            "valuation_rating": "ATRAKCYJNA", "valuation_created_at": "",
            "dividend_yield": None, "next_dividend_ex_date": "",
            "next_dividend_payment_date": "", "stop_loss": 34.0,
            "take_profit": 50.0, "target_weight": 8.0, "notes": "",
            "enabled": True, "signal": "KUP 1",
        }]
    def watchlist_filters(self): return {"markets":["GPW"],"groups":["WIG20"],"sectors":["Handel"],"indexes":["WIG20"]}
    def close(self): pass


class WatchlistWebFoundationRC160aTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(settings=BackendSettings(auth_required=False), api_factory=FakeAPI, initialize_runtime=False)

    def test_api_adds_status_and_supports_sorting(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/watchlist", params={"sort_by":"quote_status", "order":"desc"})
        self.assertEqual(response.status_code, 200)
        item = response.json()["items"][0]
        self.assertEqual(item["monitoring_status"], "AKTYWNY")
        self.assertEqual(item["quote_status"], "AKTUALNE")
        self.assertIn("change_pct", item)

    def test_frontend_contains_new_foundation(self):
        with TestClient(self.app) as client:
            html = client.get("/").text
            js = client.get("/static/watchlist.js").text
            css = client.get("/static/styles.css").text
        for token in ("RC1.6.0a", "watchlist-group-chips", "watchlist-status-filter", "watchlist-quote-gaps", 'data-watchlist-sort="change_pct"', 'data-watchlist-sort="quote_status"'):
            self.assertIn(token, html)
        for token in ("renderGroupChips()", "statusClass(status)", "monitoring_status", "quote_status"):
            self.assertIn(token, js)
        for token in (".watchlist-group-chip", ".watchlist-status-ok", ".watchlist-status-missing"):
            self.assertIn(token, css)
