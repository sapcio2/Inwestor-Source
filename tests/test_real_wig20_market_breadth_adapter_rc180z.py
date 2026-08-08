import unittest
from app.market.market_context_adapter import MarketContextDataAdapter

class T(unittest.TestCase):
    def test_merge(self):
        adapter = MarketContextDataAdapter(
            snapshot_loader=lambda *a, **k: {
                "benchmark":"WIG20","change_1d_pct":1.0,"change_20d_pct":2.0,
                "volatility_pct":15.0,"source":"TEST"
            },
            breadth_loader=lambda: {
                "advances":13,"declines":6,"unchanged":1,
                "above_ma_pct":65.0,"breadth_source":"TEST_BREADTH"
            },
        )
        r=adapter.load()
        self.assertEqual(r["advances"],13)
        self.assertEqual(r["above_ma_pct"],65.0)
        self.assertEqual(r["breadth_source"],"TEST_BREADTH")

    def test_failure_fallback(self):
        def boom(): raise RuntimeError("boom")
        adapter=MarketContextDataAdapter(
            snapshot_loader=lambda *a, **k: {
                "benchmark":"WIG20","change_1d_pct":1.0,"change_20d_pct":2.0,
                "volatility_pct":15.0,"source":"TEST"
            },
            breadth_loader=boom,
        )
        r=adapter.load()
        self.assertEqual(r["benchmark"],"WIG20")
        self.assertIsNone(r["advances"])
        self.assertEqual(r["breadth_source"],"FOUNDATION")

if __name__ == "__main__":
    unittest.main()
