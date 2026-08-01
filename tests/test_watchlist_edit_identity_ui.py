from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.ui.main_window import MainWindow


class WatchlistEditIdentityUiTests(unittest.TestCase):
    def test_edit_selected_passes_full_identity(self):
        window = SimpleNamespace(
            watchlist_tab=SimpleNamespace(
                get_selected_identity=Mock(
                    return_value=("USA", "BDX")
                )
            ),
            edit_watch=Mock(),
        )

        MainWindow.edit_selected_watch(window)

        window.edit_watch.assert_called_once_with(
            market="USA",
            ticker="BDX",
        )

    def test_edit_watch_reads_and_saves_by_identity(self):
        item = SimpleNamespace(
            market="USA",
            ticker="BDX",
            notes="note",
            enabled=True,
        )
        dialog = Mock()
        dialog.show.return_value = {
            "ticker": "BDX",
            "name": "Becton Dickinson",
            "market": "USA",
            "currency": "USD",
            "group_name": "",
            "sector": "",
            "index_name": "",
            "buy1": None,
            "buy2": None,
            "buy3": None,
            "fair_value": None,
            "fair_value_source": "UNKNOWN",
            "stop_loss": None,
            "take_profit": None,
            "target_weight": 8.0,
        }

        window = SimpleNamespace(
            refresh_watchlist=Mock(),
        )

        with (
            patch(
                "app.ui.main_window.watchlist_service."
                "get_item_by_identity",
                return_value=item,
            ) as get_item,
            patch(
                "app.ui.main_window.watchlist_service."
                "save_item_by_identity"
            ) as save_item,
            patch(
                "app.ui.main_window.watchlist_service.get_groups",
                return_value=[],
            ),
            patch(
                "app.ui.main_window.watchlist_service.get_markets",
                return_value=["USA"],
            ),
            patch(
                "app.ui.main_window.watchlist_service.get_currencies",
                return_value=["USD"],
            ),
            patch(
                "app.ui.main_window.WatchlistDialog",
                return_value=dialog,
            ),
        ):
            MainWindow.edit_watch(
                window,
                ticker="BDX",
                market="USA",
            )

        get_item.assert_called_once_with(
            market="USA",
            ticker="BDX",
        )
        save_item.assert_called_once()
        kwargs = save_item.call_args.kwargs
        self.assertEqual(kwargs["original_market"], "USA")
        self.assertEqual(kwargs["original_ticker"], "BDX")
        self.assertEqual(kwargs["market"], "USA")
        self.assertEqual(kwargs["ticker"], "BDX")
        window.refresh_watchlist.assert_called_once_with()

    def test_add_uses_identity_save_without_original_identity(self):
        dialog = Mock()
        dialog.show.return_value = {
            "ticker": "ABC",
            "name": "ABC",
            "market": "GPW",
            "currency": "PLN",
            "group_name": "",
            "sector": "",
            "index_name": "",
            "buy1": None,
            "buy2": None,
            "buy3": None,
            "fair_value": None,
            "fair_value_source": "UNKNOWN",
            "stop_loss": None,
            "take_profit": None,
            "target_weight": 8.0,
        }
        window = SimpleNamespace(
            refresh_watchlist=Mock(),
        )

        with (
            patch(
                "app.ui.main_window.watchlist_service."
                "save_item_by_identity"
            ) as save_item,
            patch(
                "app.ui.main_window.watchlist_service.get_groups",
                return_value=[],
            ),
            patch(
                "app.ui.main_window.watchlist_service.get_markets",
                return_value=[],
            ),
            patch(
                "app.ui.main_window.watchlist_service.get_currencies",
                return_value=[],
            ),
            patch(
                "app.ui.main_window.WatchlistDialog",
                return_value=dialog,
            ),
        ):
            MainWindow.edit_watch(window)

        kwargs = save_item.call_args.kwargs
        self.assertIsNone(kwargs["original_market"])
        self.assertIsNone(kwargs["original_ticker"])
        self.assertEqual(kwargs["market"], "GPW")
        self.assertEqual(kwargs["ticker"], "ABC")


if __name__ == "__main__":
    unittest.main()
