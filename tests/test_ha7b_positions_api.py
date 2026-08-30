from __future__ import annotations

import unittest
from types import SimpleNamespace

from app.backend.routes.home_assistant import home_assistant_positions


class _FakeAPI:
    def home_assistant_source_user_id(self, reader_user_id: int):
        self.reader_user_id = reader_user_id
        return 101

    def portfolio_summary(self, *, user_id: int):
        self.source_user_id = user_id
        return {
            "positions": [
                {
                    "account_number": "SHOULD-NOT-LEAK",
                    "account_type": "IKE",
                    "ticker": "DINO",
                    "ticker_full": "DINO.PL",
                    "name": "Dino Polska",
                    "market": "GPW",
                    "currency": "PLN",
                    "shares": 12.0,
                    "average_price": 410.0,
                    "current_price": 453.8,
                    "value_pln": 5445.6,
                    "unrealized_pln": 525.6,
                    "return_pct": 10.68,
                    "position_weight_pct": 7.25,
                    "sector": "Retail",
                    "quote_time": "2026-08-30T15:12:47",
                    "realized_result": 123.45,
                },
                {
                    "account_number": "ALSO-PRIVATE",
                    "ticker": "NVDA",
                    "ticker_full": "NVDA.US",
                    "name": "NVIDIA",
                    "market": "USA",
                    "currency": "USD",
                    "shares": 10.0,
                    "average_price": 120.0,
                    "current_price": 128.47,
                    "value_pln": 5000.0,
                    "unrealized_pln": 330.0,
                    "return_pct": 7.06,
                    "position_weight_pct": 6.66,
                    "sector": "Technology",
                    "quote_time": "2026-08-30T15:15:00",
                },
            ]
        }


class HA7bPositionsApiTests(unittest.TestCase):
    def test_positions_use_existing_grant_and_do_not_leak_account_fields(self):
        api = _FakeAPI()
        identity = SimpleNamespace(user={"id": 4})
        result = home_assistant_positions(identity=identity, api=api)

        self.assertEqual(result.foundation, "HA7b")
        self.assertTrue(result.read_only)
        self.assertEqual(result.reader_user_id, 4)
        self.assertEqual(result.source_user_id, 101)
        self.assertEqual(api.reader_user_id, 4)
        self.assertEqual(api.source_user_id, 101)
        self.assertEqual(len(result.positions), 2)

        payload = result.model_dump()
        serialized = repr(payload)
        self.assertNotIn("account_number", serialized)
        self.assertNotIn("account_type", serialized)
        self.assertNotIn("realized_result", serialized)
        self.assertNotIn("SHOULD-NOT-LEAK", serialized)
        self.assertEqual(payload["positions"][0]["ticker"], "DINO.PL")
        self.assertEqual(payload["positions"][1]["ticker"], "NVDA.US")

    def test_positions_contract_contains_dashboard_fields(self):
        api = _FakeAPI()
        identity = SimpleNamespace(user={"id": 4})
        payload = home_assistant_positions(identity=identity, api=api).model_dump()
        item = payload["positions"][0]

        expected = {
            "ticker",
            "name",
            "market",
            "currency",
            "shares",
            "average_price",
            "current_price",
            "value_pln",
            "unrealized_pln",
            "return_pct",
            "position_weight_pct",
            "sector",
            "quote_time",
        }
        self.assertEqual(set(item), expected)


    def test_same_ticker_from_two_accounts_is_aggregated(self):
        identity = SimpleNamespace(user={"id": 4})

        class FakeApi:
            def home_assistant_source_user_id(self, reader_user_id):
                return 1

            def portfolio_summary(self, user_id):
                return {"positions": [
                    {"ticker_full":"ATG.PL","ticker":"ATG","name":"ATM","market":"GPW","currency":"PLN","shares":2200.0,"average_price":3.951590909090909,"current_price":3.68,"value_pln":8096.0,"unrealized_pln":-597.5,"return_pct":-6.87,"position_weight_pct":5.54,"sector":"Communication Services","quote_time":"2026-08-30T15:12:47"},
                    {"ticker_full":"ATG.PL","ticker":"ATG","name":"ATM","market":"GPW","currency":"PLN","shares":1000.0,"average_price":3.65,"current_price":3.68,"value_pln":3680.0,"unrealized_pln":30.0,"return_pct":0.82,"position_weight_pct":2.52,"sector":"Communication Services","quote_time":"2026-08-30T15:12:47"},
                ]}

        result = home_assistant_positions(identity=identity, api=FakeApi())
        self.assertEqual(len(result.positions), 1)
        item = result.positions[0]
        self.assertEqual(item.ticker, "ATG.PL")
        self.assertAlmostEqual(item.shares, 3200.0, places=6)
        self.assertAlmostEqual(item.value_pln, 11776.0, places=6)
        self.assertAlmostEqual(item.unrealized_pln, -567.5, places=6)
        self.assertAlmostEqual(item.average_price, (2200.0*3.951590909090909 + 1000.0*3.65)/3200.0, places=9)
        self.assertAlmostEqual(item.position_weight_pct, 8.06, places=6)

if __name__ == "__main__":
    unittest.main()
