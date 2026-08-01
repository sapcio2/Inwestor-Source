from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.ui.watchlist_tab import WatchlistTab


class WatchlistVisibleColumnsPersistenceTests(unittest.TestCase):
    def test_load_returns_defaults_without_saved_columns(self):
        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value={},
        ):
            result = WatchlistTab._load_visible_columns()

        self.assertEqual(
            result,
            WatchlistTab.DEFAULT_VISIBLE_COLUMNS,
        )

    def test_load_restores_saved_columns_in_table_order(self):
        config = {
            "ui": {
                "watchlist_visible_columns": [
                    "status",
                    "ticker",
                    "name",
                ],
            },
        }

        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value=config,
        ):
            result = WatchlistTab._load_visible_columns()

        self.assertEqual(
            result,
            ("ticker", "name", "status"),
        )

    def test_load_ignores_unknown_columns(self):
        config = {
            "ui": {
                "watchlist_visible_columns": [
                    "ticker",
                    "future_column",
                    "market",
                ],
            },
        }

        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value=config,
        ):
            result = WatchlistTab._load_visible_columns()

        self.assertEqual(
            result,
            ("ticker", "market"),
        )

    def test_invalid_saved_value_uses_defaults(self):
        config = {
            "ui": {
                "watchlist_visible_columns": "ticker,name",
            },
        }

        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value=config,
        ):
            result = WatchlistTab._load_visible_columns()

        self.assertEqual(
            result,
            WatchlistTab.DEFAULT_VISIBLE_COLUMNS,
        )

    def test_save_preserves_filters_theme_and_other_sections(self):
        config = {
            "ui": {
                "default_theme": "dark",
                "watchlist_filters": {
                    "market": "USA",
                },
            },
            "scanner": {
                "profile": "NASDAQ100",
            },
        }
        tab = SimpleNamespace(
            CONFIG_SECTION=WatchlistTab.CONFIG_SECTION,
            COLUMNS_CONFIG_KEY=WatchlistTab.COLUMNS_CONFIG_KEY,
            _visible_columns=("ticker", "market", "name"),
        )

        with (
            patch(
                "app.ui.watchlist_tab.load_config",
                return_value=config,
            ),
            patch(
                "app.ui.watchlist_tab.save_config",
            ) as save,
        ):
            result = WatchlistTab._save_visible_columns(tab)

        self.assertTrue(result)
        saved = save.call_args.args[0]

        self.assertEqual(
            saved["ui"]["default_theme"],
            "dark",
        )
        self.assertEqual(
            saved["ui"]["watchlist_filters"]["market"],
            "USA",
        )
        self.assertEqual(
            saved["scanner"]["profile"],
            "NASDAQ100",
        )
        self.assertEqual(
            saved["ui"]["watchlist_visible_columns"],
            ["ticker", "market", "name"],
        )

    def test_unchanged_columns_do_not_write_file(self):
        config = {
            "ui": {
                "watchlist_visible_columns": [
                    "ticker",
                    "market",
                    "name",
                ],
            },
        }
        tab = SimpleNamespace(
            CONFIG_SECTION=WatchlistTab.CONFIG_SECTION,
            COLUMNS_CONFIG_KEY=WatchlistTab.COLUMNS_CONFIG_KEY,
            _visible_columns=("ticker", "market", "name"),
        )

        with (
            patch(
                "app.ui.watchlist_tab.load_config",
                return_value=config,
            ),
            patch(
                "app.ui.watchlist_tab.save_config",
            ) as save,
        ):
            result = WatchlistTab._save_visible_columns(tab)

        self.assertFalse(result)
        save.assert_not_called()

    def test_apply_visible_columns_saves_new_selection(self):
        tree = Mock()
        tab = SimpleNamespace(
            tree=tree,
            _visible_columns=(),
            _save_visible_columns=Mock(
                return_value=True,
            ),
        )

        result = WatchlistTab._apply_visible_columns(
            tab,
            ("ticker", "name"),
        )

        self.assertEqual(
            result,
            ("ticker", "name"),
        )
        tab._save_visible_columns.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
