from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from app.ui.watchlist_tab import WatchlistTab


class WatchlistFilterPresetsTests(unittest.TestCase):
    def test_expected_presets_are_registered(self):
        labels = [
            label
            for label, _values in WatchlistTab.FILTER_PRESETS
        ]

        self.assertEqual(
            labels,
            [
                "Wszystkie",
                "GPW",
                "USA",
                "WIG20",
                "mWIG40",
                "sWIG80",
                "NASDAQ100",
                "S&P500",
                "Dywidendowe",
            ],
        )

    def test_wig20_preset_sets_market_and_index(self):
        values = WatchlistTab._preset_values("wig20")

        self.assertEqual(values["market"], "GPW")
        self.assertEqual(values["index_name"], "WIG20")
        self.assertEqual(values["group"], "Wszystkie")

    def test_usa_preset_clears_other_filters(self):
        values = WatchlistTab._preset_values("USA")

        self.assertEqual(
            values,
            {
                "market": "USA",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "Wszystkie",
                "status": "Wszystkie",
                "search": "",
            },
        )

    def test_dividend_preset_uses_existing_group_name(self):
        values = WatchlistTab._preset_values("Dywidendowe")

        self.assertEqual(values["group"], "Dividend")
        self.assertEqual(values["market"], "Wszystkie")

    def test_unknown_preset_returns_none(self):
        self.assertIsNone(
            WatchlistTab._preset_values("Nie istnieje")
        )

    def test_apply_preset_sets_all_variables_and_refreshes(self):
        tab = SimpleNamespace(
            market_var=Mock(),
            group_var=Mock(),
            sector_var=Mock(),
            index_var=Mock(),
            status_var=Mock(),
            search_var=Mock(),
            refresh=Mock(),
        )

        result = WatchlistTab._apply_filter_preset(
            tab,
            "NASDAQ100",
        )

        self.assertTrue(result)
        tab.market_var.set.assert_called_once_with("USA")
        tab.group_var.set.assert_called_once_with("Wszystkie")
        tab.sector_var.set.assert_called_once_with("Wszystkie")
        tab.index_var.set.assert_called_once_with("NASDAQ100")
        tab.status_var.set.assert_called_once_with("Wszystkie")
        tab.search_var.set.assert_called_once_with("")
        tab.refresh.assert_called_once_with()

    def test_apply_unknown_preset_does_not_refresh(self):
        tab = SimpleNamespace(
            refresh=Mock(),
        )

        result = WatchlistTab._apply_filter_preset(
            tab,
            "Nie istnieje",
        )

        self.assertFalse(result)
        tab.refresh.assert_not_called()


if __name__ == "__main__":
    unittest.main()
