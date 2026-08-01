from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.ui.watchlist_tab import WatchlistTab


class _Var:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class WatchlistFilterPersistenceTests(unittest.TestCase):
    def test_load_returns_defaults_without_saved_config(self):
        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value={},
        ):
            state = WatchlistTab._load_filter_state()

        self.assertEqual(
            state,
            WatchlistTab.FILTER_DEFAULTS,
        )

    def test_load_restores_saved_filter_state(self):
        config = {
            "ui": {
                "default_theme": "dark",
                "watchlist_filters": {
                    "market": "USA",
                    "group": "Technology",
                    "sector": "Software",
                    "index_name": "NASDAQ100",
                    "status": "Aktywne",
                    "search": "nvda",
                },
            },
        }

        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value=config,
        ):
            state = WatchlistTab._load_filter_state()

        self.assertEqual(state["market"], "USA")
        self.assertEqual(state["index_name"], "NASDAQ100")
        self.assertEqual(state["search"], "nvda")

    def test_invalid_saved_values_use_safe_defaults(self):
        config = {
            "ui": {
                "watchlist_filters": {
                    "market": 123,
                    "status": "Niepoprawny",
                    "search": None,
                },
            },
        }

        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value=config,
        ):
            state = WatchlistTab._load_filter_state()

        self.assertEqual(state["market"], "Wszystkie")
        self.assertEqual(state["status"], "Wszystkie")
        self.assertEqual(state["search"], "")

    def test_save_preserves_other_configuration(self):
        original = {
            "ui": {
                "default_theme": "dark",
            },
            "scanner": {
                "profile": "WIG20",
            },
        }
        tab = SimpleNamespace(
            CONFIG_SECTION=WatchlistTab.CONFIG_SECTION,
            CONFIG_KEY=WatchlistTab.CONFIG_KEY,
            _current_filter_state=Mock(
                return_value={
                    "market": "USA",
                    "group": "Wszystkie",
                    "sector": "Wszystkie",
                    "index_name": "NASDAQ100",
                    "status": "Aktywne",
                    "search": "nvda",
                }
            ),
            _normalized_filter_state=(
                WatchlistTab._normalized_filter_state
            ),
        )

        with (
            patch(
                "app.ui.watchlist_tab.load_config",
                return_value=original,
            ),
            patch(
                "app.ui.watchlist_tab.save_config",
            ) as save,
        ):
            result = WatchlistTab._save_filter_state(tab)

        self.assertTrue(result)
        saved = save.call_args.args[0]
        self.assertEqual(
            saved["ui"]["default_theme"],
            "dark",
        )
        self.assertEqual(
            saved["scanner"]["profile"],
            "WIG20",
        )
        self.assertEqual(
            saved["ui"]["watchlist_filters"]["market"],
            "USA",
        )

    def test_unchanged_state_does_not_write_file(self):
        state = {
            "market": "GPW",
            "group": "Wszystkie",
            "sector": "Wszystkie",
            "index_name": "WIG20",
            "status": "Wszystkie",
            "search": "",
        }
        tab = SimpleNamespace(
            CONFIG_SECTION=WatchlistTab.CONFIG_SECTION,
            CONFIG_KEY=WatchlistTab.CONFIG_KEY,
            _current_filter_state=Mock(
                return_value=state,
            ),
            _normalized_filter_state=(
                WatchlistTab._normalized_filter_state
            ),
        )
        config = {
            "ui": {
                "watchlist_filters": dict(state),
            },
        }

        with (
            patch(
                "app.ui.watchlist_tab.load_config",
                return_value=config,
            ),
            patch(
                "app.ui.watchlist_tab.save_config",
            ) as save,
        ):
            result = WatchlistTab._save_filter_state(tab)

        self.assertFalse(result)
        save.assert_not_called()

    def test_current_state_reads_all_filter_variables(self):
        tab = SimpleNamespace(
            market_var=_Var(" USA "),
            group_var=_Var("Technology"),
            sector_var=_Var("Software"),
            index_var=_Var("NASDAQ100"),
            status_var=_Var("Aktywne"),
            search_var=_Var(" nvda "),
            _normalized_filter_state=(
                WatchlistTab._normalized_filter_state
            ),
        )

        state = WatchlistTab._current_filter_state(tab)

        self.assertEqual(
            state,
            {
                "market": "USA",
                "group": "Technology",
                "sector": "Software",
                "index_name": "NASDAQ100",
                "status": "Aktywne",
                "search": "nvda",
            },
        )


if __name__ == "__main__":
    unittest.main()
