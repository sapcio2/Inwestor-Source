from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.ui.watchlist_tab import WatchlistTab


class WatchlistColumnWidthsPersistenceTests(unittest.TestCase):
    def test_normalize_uses_defaults_for_invalid_values(self):
        result = WatchlistTab.normalize_column_widths(
            {
                "ticker": "120",
                "market": None,
                "unknown": 999,
            }
        )

        self.assertEqual(result["ticker"], 120)
        self.assertEqual(
            result["market"],
            WatchlistTab.DEFAULT_COLUMN_WIDTHS["market"],
        )
        self.assertNotIn("unknown", result)

    def test_normalize_clamps_widths_to_safe_range(self):
        result = WatchlistTab.normalize_column_widths(
            {
                "ticker": 1,
                "name": 5000,
            }
        )

        self.assertEqual(
            result["ticker"],
            WatchlistTab.MIN_COLUMN_WIDTH,
        )
        self.assertEqual(
            result["name"],
            WatchlistTab.MAX_COLUMN_WIDTH,
        )

    def test_load_restores_saved_widths(self):
        config = {
            "ui": {
                "watchlist_column_widths": {
                    "ticker": 125,
                    "name": 240,
                },
            },
        }

        with patch(
            "app.ui.watchlist_tab.load_config",
            return_value=config,
        ):
            result = WatchlistTab._load_column_widths()

        self.assertEqual(result["ticker"], 125)
        self.assertEqual(result["name"], 240)

    def test_save_preserves_other_ui_settings(self):
        config = {
            "ui": {
                "default_theme": "dark",
                "watchlist_visible_columns": [
                    "ticker",
                    "name",
                ],
            },
        }
        widths = dict(WatchlistTab.DEFAULT_COLUMN_WIDTHS)
        widths["ticker"] = 130

        tab = SimpleNamespace(
            CONFIG_SECTION=WatchlistTab.CONFIG_SECTION,
            COLUMN_WIDTHS_CONFIG_KEY=(
                WatchlistTab.COLUMN_WIDTHS_CONFIG_KEY
            ),
            _column_widths=widths,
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
            result = WatchlistTab._save_column_widths(tab)

        self.assertTrue(result)
        saved = save.call_args.args[0]
        self.assertEqual(saved["ui"]["default_theme"], "dark")
        self.assertEqual(
            saved["ui"]["watchlist_visible_columns"],
            ["ticker", "name"],
        )
        self.assertEqual(
            saved["ui"]["watchlist_column_widths"]["ticker"],
            130,
        )

    def test_unchanged_widths_do_not_write_file(self):
        widths = dict(WatchlistTab.DEFAULT_COLUMN_WIDTHS)
        config = {
            "ui": {
                "watchlist_column_widths": dict(widths),
            },
        }
        tab = SimpleNamespace(
            CONFIG_SECTION=WatchlistTab.CONFIG_SECTION,
            COLUMN_WIDTHS_CONFIG_KEY=(
                WatchlistTab.COLUMN_WIDTHS_CONFIG_KEY
            ),
            _column_widths=widths,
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
            result = WatchlistTab._save_column_widths(tab)

        self.assertFalse(result)
        save.assert_not_called()

    def test_capture_reads_all_tree_widths(self):
        tree = Mock()

        def column_value(column, option=None):
            self.assertEqual(option, "width")
            return 100 + WatchlistTab.COLUMNS.index(column)

        tree.column.side_effect = column_value
        tab = SimpleNamespace(
            tree=tree,
            COLUMNS=WatchlistTab.COLUMNS,
            _column_widths={},
        )

        result = WatchlistTab._capture_column_widths(tab)

        self.assertEqual(
            len(result),
            len(WatchlistTab.COLUMNS),
        )
        self.assertEqual(result["ticker"], 100)

    def test_release_on_separator_schedules_save(self):
        tree = Mock()
        tree.identify_region.return_value = "separator"
        callback = Mock()
        tab = SimpleNamespace(
            tree=tree,
            after_idle=Mock(),
            _capture_and_save_column_widths=callback,
        )
        event = SimpleNamespace(x=100, y=20)

        WatchlistTab._on_tree_button_release(tab, event)

        tab.after_idle.assert_called_once_with(callback)

    def test_release_outside_separator_does_nothing(self):
        tree = Mock()
        tree.identify_region.return_value = "heading"
        tab = SimpleNamespace(
            tree=tree,
            after_idle=Mock(),
        )
        event = SimpleNamespace(x=100, y=20)

        WatchlistTab._on_tree_button_release(tab, event)

        tab.after_idle.assert_not_called()


if __name__ == "__main__":
    unittest.main()
