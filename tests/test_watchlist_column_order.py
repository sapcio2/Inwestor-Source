from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from app.ui.watchlist_tab import WatchlistTab


class WatchlistColumnOrderTests(unittest.TestCase):
    def test_normalize_preserves_requested_order(self):
        self.assertEqual(
            WatchlistTab.normalize_visible_columns(
                ("status", "ticker", "name")
            ),
            ("status", "ticker", "name"),
        )

    def test_normalize_removes_duplicates_and_unknowns(self):
        self.assertEqual(
            WatchlistTab.normalize_visible_columns(
                ("name", "unknown", "ticker", "name", "market")
            ),
            ("name", "ticker", "market"),
        )

    def test_load_restores_saved_order(self):
        config = {"ui": {"watchlist_visible_columns": ["status", "ticker", "name"]}}
        with patch("app.ui.watchlist_tab.load_config", return_value=config):
            result = WatchlistTab._load_visible_columns()
        self.assertEqual(result, ("status", "ticker", "name"))

    def test_apply_uses_requested_order(self):
        tree = Mock()
        tab = SimpleNamespace(
            tree=tree,
            _visible_columns=(),
            _save_visible_columns=Mock(return_value=True),
        )
        result = WatchlistTab._apply_visible_columns(
            tab, ("name", "ticker", "status")
        )
        self.assertEqual(result, ("name", "ticker", "status"))
        tree.configure.assert_called_once_with(displaycolumns=result)

    def test_dialog_receives_visible_then_hidden(self):
        tab = SimpleNamespace(
            COLUMNS=WatchlistTab.COLUMNS,
            _visible_columns=("name", "ticker"),
            _apply_visible_columns=Mock(),
        )
        dialog = Mock()
        dialog.show.return_value = None
        with patch(
            "app.ui.watchlist_tab.WatchlistColumnsDialog",
            return_value=dialog,
        ) as dialog_class:
            WatchlistTab._configure_visible_columns(tab)
        ids = tuple(c for c, _h in dialog_class.call_args.kwargs["columns"])
        self.assertEqual(ids[:2], ("name", "ticker"))
        self.assertEqual(set(ids), set(WatchlistTab.COLUMNS))


if __name__ == "__main__":
    unittest.main()
