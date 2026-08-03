from unittest.mock import patch
import unittest

from app.market import quotes


class FakeSeries:
    def __init__(self, values):
        self._values = list(values)

    def dropna(self):
        return self

    def tolist(self):
        return list(self._values)

    @property
    def iloc(self):
        class Indexer:
            def __init__(self, values):
                self.values = values

            def __getitem__(self, index):
                return self.values[index]

        return Indexer(self._values)

    @property
    def empty(self):
        return not self._values


class FakeFrame:
    def __init__(self, closes):
        self.empty = not closes
        self._close = FakeSeries(closes)

    def __contains__(self, key):
        return key == "Close"

    def __getitem__(self, key):
        if key != "Close":
            raise KeyError(key)
        return self._close

    def copy(self):
        return FakeFrame(self._close.tolist())


class MarketQuotesHistoryTests(unittest.TestCase):
    def setUp(self):
        quotes.clear_history_cache()

    def test_benchmark_snapshot_calculates_changes_and_volatility(self):
        closes = [100 + index for index in range(25)]

        with patch.object(
            quotes,
            "history",
            return_value=FakeFrame(closes),
        ):
            result = quotes.benchmark_snapshot(
                "^WIG20",
                benchmark="WIG20",
                use_cache=False,
            )

        self.assertEqual(result["benchmark"], "WIG20")
        self.assertEqual(result["source"], "YAHOO_FINANCE")
        self.assertAlmostEqual(
            result["change_1d_pct"],
            (124 / 123 - 1) * 100,
        )
        self.assertAlmostEqual(
            result["change_20d_pct"],
            (124 / 104 - 1) * 100,
        )
        self.assertIsNotNone(result["volatility_pct"])

    def test_benchmark_snapshot_requires_two_prices(self):
        with patch.object(
            quotes,
            "history",
            return_value=FakeFrame([100]),
        ):
            result = quotes.benchmark_snapshot(use_cache=False)

        self.assertIsNone(result)

    def test_latest_price_uses_shared_history_function(self):
        with patch.object(
            quotes,
            "history",
            return_value=FakeFrame([100, 105]),
        ) as mocked:
            result = quotes.latest_price("TEST")

        self.assertEqual(result, 105.0)
        mocked.assert_called_once()


class YahooEtfProxyFallbackTests(unittest.TestCase):
    def setUp(self):
        quotes.clear_history_cache()

    def test_etf_proxy_is_used_when_index_history_is_incomplete(self):
        index_frame = FakeFrame([3943.04])
        proxy_frame = FakeFrame(
            [60.0 + index * 0.2 for index in range(30)]
        )

        def fake_history(symbol, **kwargs):
            if symbol == "WIG20.WA":
                return index_frame
            if symbol == "ETFBW20TR.WA":
                return proxy_frame
            raise AssertionError(symbol)

        with patch.object(
            quotes,
            "history",
            side_effect=fake_history,
        ), patch.object(
            quotes,
            "stooq_history",
        ) as stooq_mock:
            result = quotes.benchmark_snapshot(
                "WIG20.WA",
                benchmark="WIG20",
                use_cache=False,
                proxy_symbol="ETFBW20TR.WA",
            )

        self.assertEqual(
            result["source"],
            "YAHOO_FINANCE_ETF_PROXY",
        )
        self.assertEqual(result["benchmark"], "WIG20_PROXY")
        self.assertEqual(result["symbol"], "ETFBW20TR.WA")
        self.assertIsNotNone(result["change_20d_pct"])
        stooq_mock.assert_not_called()

    def test_foundation_is_used_when_index_and_proxy_are_incomplete(self):
        def fake_history(symbol, **kwargs):
            return FakeFrame([100.0])

        with patch.object(
            quotes,
            "history",
            side_effect=fake_history,
        ):
            result = quotes.benchmark_snapshot(
                "WIG20.WA",
                benchmark="WIG20",
                use_cache=False,
                proxy_symbol="ETFBW20TR.WA",
            )

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()


class FakeResponse:
    def __init__(self, text):
        self.payload = text.encode("utf-8")

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class StooqBenchmarkFallbackTests(unittest.TestCase):
    def setUp(self):
        quotes.clear_history_cache()

    def test_stooq_history_parses_polish_csv(self):
        payload = (
            "Data,Otwarcie,Najwyzszy,Najnizszy,Zamkniecie,Wolumen\n"
            "2026-07-31,3800,3820,3790,3810,0\n"
            "2026-08-01,3810,3840,3805,3830,0\n"
        )

        rows = quotes.stooq_history(
            "wig20",
            use_cache=False,
            opener=lambda *args, **kwargs: FakeResponse(payload),
        )

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[-1]["close"], 3830.0)

    def test_benchmark_snapshot_prefers_yahoo_when_history_is_complete(self):
        yahoo = FakeFrame([100 + index for index in range(25)])

        with patch.object(
            quotes,
            "history",
            return_value=yahoo,
        ), patch.object(
            quotes,
            "stooq_history",
        ) as stooq_mock:
            result = quotes.benchmark_snapshot(
                "WIG20.WA",
                benchmark="WIG20",
                use_cache=False,
            )

        self.assertEqual(result["source"], "YAHOO_FINANCE")
        stooq_mock.assert_not_called()
