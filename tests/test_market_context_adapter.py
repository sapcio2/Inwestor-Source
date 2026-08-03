import unittest

from app.market.market_context_adapter import (
    MarketContextDataAdapter,
)


class MarketContextDataAdapterTests(unittest.TestCase):
    def test_real_snapshot_is_normalized(self):
        def loader(
            symbol,
            *,
            benchmark,
            stooq_symbol,
            proxy_symbol,
        ):
            self.assertEqual(symbol, "WIG20.WA")
            self.assertEqual(benchmark, "WIG20")
            self.assertEqual(stooq_symbol, "wig20")
            self.assertEqual(proxy_symbol, "ETFBW20TR.WA")
            return {
                "benchmark": "WIG20",
                "change_1d_pct": 0.5,
                "change_20d_pct": 4.2,
                "volatility_pct": 16.0,
                "source": "YAHOO_FINANCE",
            }

        adapter = MarketContextDataAdapter(
            snapshot_loader=loader,
        )

        result = adapter.load()

        self.assertEqual(result["benchmark"], "WIG20")
        self.assertEqual(result["source"], "YAHOO_FINANCE")
        self.assertEqual(result["change_20d_pct"], 4.2)

    def test_provider_failure_returns_foundation(self):
        def loader(*args, **kwargs):
            raise RuntimeError("provider unavailable")

        result = MarketContextDataAdapter(
            snapshot_loader=loader,
        ).load()

        self.assertEqual(result["source"], "FOUNDATION")
        self.assertIsNone(result["change_1d_pct"])
        self.assertEqual(result["benchmark"], "WIG20")

    def test_empty_provider_result_returns_foundation(self):
        result = MarketContextDataAdapter(
            snapshot_loader=lambda *args, **kwargs: None,
        ).load()

        self.assertEqual(result["source"], "FOUNDATION")


    def test_proxy_source_is_preserved(self):
        def loader(
            symbol,
            *,
            benchmark,
            stooq_symbol,
            proxy_symbol,
        ):
            return {
                "benchmark": benchmark,
                "change_1d_pct": 0.3,
                "change_20d_pct": 3.1,
                "volatility_pct": 17.0,
                "source": "YAHOO_FINANCE_ETF_PROXY",
            }

        result = MarketContextDataAdapter(
            snapshot_loader=loader,
        ).load()

        self.assertEqual(
            result["source"],
            "YAHOO_FINANCE_ETF_PROXY",
        )


if __name__ == "__main__":
    unittest.main()
