import unittest
from unittest.mock import patch
import pandas as pd
from app.market.quotes import wig20_breadth_snapshot

class T(unittest.TestCase):
    def frame(self, closes):
        return pd.DataFrame({"Close": closes})

    @patch("app.market.quotes.history")
    def test_full_coverage(self, history_mock):
        def side_effect(symbol, **kwargs):
            closes = [100.0 + i for i in range(25)]
            bucket = sum(ord(c) for c in symbol) % 3
            closes[-1] = closes[-2] + (2.0 if bucket == 0 else -2.0 if bucket == 1 else 0.0)
            return self.frame(closes)
        history_mock.side_effect = side_effect
        result = wig20_breadth_snapshot(use_cache=False)
        self.assertEqual(result["breadth_total_count"], 20)
        self.assertEqual(result["breadth_coverage_count"], 20)
        self.assertEqual(result["advances"] + result["declines"] + result["unchanged"], 20)
        self.assertIsNotNone(result["above_ma_pct"])

    @patch("app.market.quotes.history")
    def test_insufficient_coverage(self, history_mock):
        calls = {"n": 0}
        def side_effect(symbol, **kwargs):
            calls["n"] += 1
            if calls["n"] <= 14:
                return self.frame([100.0] * 20 + [101.0, 102.0])
            raise RuntimeError("provider unavailable")
        history_mock.side_effect = side_effect
        result = wig20_breadth_snapshot(use_cache=False)
        self.assertEqual(result["breadth_required_count"], 15)
        self.assertEqual(result["breadth_coverage_count"], 14)
        self.assertIsNone(result["advances"])
        self.assertIsNone(result["above_ma_pct"])

if __name__ == "__main__":
    unittest.main()
