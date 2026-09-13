from __future__ import annotations

import unittest
from types import SimpleNamespace

from fastapi import HTTPException

from app.backend.routes.home_assistant import home_assistant_buy_signals


class FakeAPI:
    def __init__(self, source_user_id=2):
        self.source_user_id = source_user_id
        self.calls = []

    def home_assistant_source_user_id(self, reader_user_id):
        self.calls.append(("grant", reader_user_id))
        return self.source_user_id

    def watchlist_items(self, *, enabled_only=True, user_id=None):
        self.calls.append(("watchlist", enabled_only, user_id))
        return [
            {
                "ticker": "PZU", "name": "PZU", "market": "GPW", "currency": "PLN",
                "current_price": 66.0, "quote_time": "2026-09-13T12:00:00", "signal": "KUP 1",
                "buy1": 67.5, "buy2": 65.0, "buy3": 62.0, "notes": "SECRET",
            },
            {
                "ticker": "NVDA", "name": "NVIDIA", "market": "USA", "currency": "USD",
                "current_price": 199.0, "quote_time": "2026-09-13T12:01:00", "signal": "KUP 2",
                "buy1": 204.0, "buy2": 200.0, "buy3": 194.0,
            },
            {
                "ticker": "IBM", "name": "IBM", "market": "USA", "currency": "USD",
                "current_price": 203.0, "quote_time": "2026-09-13T12:02:00", "signal": "KUP 3",
                "buy1": 213.0, "buy2": 210.0, "buy3": 205.0,
            },
            {
                "ticker": "MSFT", "name": "Microsoft", "market": "USA", "currency": "USD",
                "current_price": 520.0, "quote_time": "2026-09-13T12:03:00", "signal": "CZEKAJ",
            },
            {
                "ticker": "ALE", "name": "Allegro", "market": "GPW", "currency": "PLN",
                "current_price": 44.4, "quote_time": "2026-09-13T12:04:00", "signal": "BLISKO ZAKUPU",
            },
        ]


class HA9aBuySignalsAPITests(unittest.TestCase):
    def test_groups_only_buy_signals_and_uses_source_user_scope(self):
        api = FakeAPI(source_user_id=2)
        result = home_assistant_buy_signals(
            identity=SimpleNamespace(user={"id": 4}),
            api=api,
        )
        payload = result.model_dump()
        self.assertEqual(payload["foundation"], "HA9a")
        self.assertTrue(payload["read_only"])
        self.assertEqual(payload["reader_user_id"], 4)
        self.assertEqual(payload["source_user_id"], 2)
        self.assertEqual(payload["total"], 3)
        self.assertEqual(payload["counts"], {"KUP 1": 1, "KUP 2": 1, "KUP 3": 1})
        self.assertEqual([x["ticker"] for x in payload["kup1"]], ["PZU"])
        self.assertEqual([x["ticker"] for x in payload["kup2"]], ["NVDA"])
        self.assertEqual([x["ticker"] for x in payload["kup3"]], ["IBM"])
        self.assertIn(("watchlist", True, 2), api.calls)

    def test_does_not_expose_private_purchase_levels_or_notes(self):
        payload = home_assistant_buy_signals(
            identity=SimpleNamespace(user={"id": 4}), api=FakeAPI()
        ).model_dump()
        raw = repr(payload)
        for forbidden in ("buy1", "buy2", "buy3", "stop_loss", "take_profit", "target_weight", "notes", "SECRET"):
            self.assertNotIn(forbidden, raw)

    def test_requires_active_data_grant(self):
        with self.assertRaises(HTTPException) as ctx:
            home_assistant_buy_signals(
                identity=SimpleNamespace(user={"id": 4}), api=FakeAPI(source_user_id=None)
            )
        self.assertEqual(ctx.exception.status_code, 403)

    def test_stable_sorting_inside_groups(self):
        api = FakeAPI()
        original = api.watchlist_items
        def reordered(*, enabled_only=True, user_id=None):
            data = original(enabled_only=enabled_only, user_id=user_id)
            data.extend([
                {"ticker":"AAA","name":"AAA","market":"GPW","currency":"PLN","current_price":1,"quote_time":"","signal":"KUP 1"},
                {"ticker":"ZZZ","name":"ZZZ","market":"GPW","currency":"PLN","current_price":1,"quote_time":"","signal":"KUP 1"},
            ])
            return list(reversed(data))
        api.watchlist_items = reordered
        result = home_assistant_buy_signals(identity=SimpleNamespace(user={"id": 4}), api=api)
        self.assertEqual([x.ticker for x in result.kup1], ["AAA", "PZU", "ZZZ"])


if __name__ == "__main__":
    unittest.main()
