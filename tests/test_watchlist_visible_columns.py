from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.ui.watchlist_tab import WatchlistTab


class WatchlistVisibleColumnsTests(unittest.TestCase):
    def test_column_definitions_match_columns_and_headings(self):
        definitions = WatchlistTab.column_definitions()

        self.assertEqual(len(definitions), len(WatchlistTab.COLUMNS))
        self.assertEqual(
            definitions[0],
            ("ticker", "Ticker"),
        )
        self.assertEqual(
            definitions[-1],
            ("status", "Status"),
        )

    def test_normalize_keeps_table_order(self):
        result = WatchlistTab.normalize_visible_columns(
            ("status", "ticker", "name"),
        )

        self.assertEqual(
            result,
            ("ticker", "name", "status"),
        )

    def test_normalize_removes_unknowns_and_duplicates(self):
        result = WatchlistTab.normalize_visible_columns(
            ("ticker", "unknown", "ticker", "market"),
        )

        self.assertEqual(
            result,
            ("ticker", "market"),
        )

    def test_empty_selection_restores_defaults(self):
        result = WatchlistTab.normalize_visible_columns(())

        self.assertEqual(
            result,
            WatchlistTab.DEFAULT_VISIBLE_COLUMNS,
        )

    def test_apply_visible_columns_updates_tree(self):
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
            ("ticker", "name", "price"),
        )

        self.assertEqual(
            result,
            ("ticker", "name", "price"),
        )
        self.assertEqual(
            tab._visible_columns,
            result,
        )
        tree.configure.assert_called_once_with(
            displaycolumns=result,
        )
        tab._save_visible_columns.assert_called_once_with()

    def test_configure_columns_applies_dialog_result(self):
        tab = SimpleNamespace(
            _visible_columns=("ticker", "name"),
            _apply_visible_columns=Mock(),
        )
        dialog = Mock()
        dialog.show.return_value = (
            "ticker",
            "market",
            "name",
        )

        with patch(
            "app.ui.watchlist_tab.WatchlistColumnsDialog",
            return_value=dialog,
        ) as dialog_class:
            WatchlistTab._configure_visible_columns(tab)

        dialog_class.assert_called_once()
        tab._apply_visible_columns.assert_called_once_with(
            ("ticker", "market", "name"),
        )

    def test_cancel_does_not_change_columns(self):
        tab = SimpleNamespace(
            _visible_columns=("ticker", "name"),
            _apply_visible_columns=Mock(),
        )
        dialog = Mock()
        dialog.show.return_value = None

        with patch(
            "app.ui.watchlist_tab.WatchlistColumnsDialog",
            return_value=dialog,
        ):
            WatchlistTab._configure_visible_columns(tab)

        tab._apply_visible_columns.assert_not_called()


if __name__ == "__main__":
    unittest.main()
