from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from app.ui.watchlist_tab import WatchlistTab


class WatchlistFilterUxTests(unittest.TestCase):
    @staticmethod
    def _item(**overrides):
        values = {
            "ticker": "BDX",
            "market": "GPW",
            "name": "Budimex",
            "group_name": "WIG20",
            "sector": "Budownictwo",
            "index_name": "WIG20",
            "enabled": True,
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_matches_all_filters(self):
        item = self._item()

        self.assertTrue(
            WatchlistTab._matches_filters(
                item,
                market="GPW",
                group="WIG20",
                sector="Budownictwo",
                index_name="WIG20",
                status="Aktywne",
                search="budimex",
            )
        )

    def test_rejects_wrong_market(self):
        self.assertFalse(
            WatchlistTab._matches_filters(
                self._item(),
                market="USA",
            )
        )

    def test_search_includes_market_and_ticker(self):
        item = self._item()

        self.assertTrue(
            WatchlistTab._matches_filters(item, search="gpw")
        )
        self.assertTrue(
            WatchlistTab._matches_filters(item, search="bdx")
        )

    def test_status_filter_distinguishes_disabled_items(self):
        disabled = self._item(enabled=False)

        self.assertTrue(
            WatchlistTab._matches_filters(
                disabled,
                status="Wyłączone",
            )
        )
        self.assertFalse(
            WatchlistTab._matches_filters(
                disabled,
                status="Aktywne",
            )
        )

    def test_filter_comparison_is_case_insensitive(self):
        item = self._item(
            market="usa",
            group_name="Technology",
            sector="Software",
            index_name="NASDAQ100",
        )

        self.assertTrue(
            WatchlistTab._matches_filters(
                item,
                market="USA",
                group="technology",
                sector="software",
                index_name="nasdaq100",
            )
        )

    def test_reset_filters_restores_defaults_and_refreshes(self):
        tab = SimpleNamespace(
            market_var=Mock(),
            group_var=Mock(),
            sector_var=Mock(),
            index_var=Mock(),
            status_var=Mock(),
            search_var=Mock(),
            refresh=Mock(),
        )

        WatchlistTab._reset_filters(tab)

        tab.market_var.set.assert_called_once_with("Wszystkie")
        tab.group_var.set.assert_called_once_with("Wszystkie")
        tab.sector_var.set.assert_called_once_with("Wszystkie")
        tab.index_var.set.assert_called_once_with("Wszystkie")
        tab.status_var.set.assert_called_once_with("Wszystkie")
        tab.search_var.set.assert_called_once_with("")
        tab.refresh.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
