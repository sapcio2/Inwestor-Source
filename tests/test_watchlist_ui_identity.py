from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.ui.main_window import MainWindow
from app.ui.watchlist_tab import WatchlistTab


class _TreeStub:
    def __init__(self, values):
        self._values = values

    def selection(self):
        return ("row-1",)

    def item(self, _item, _option):
        return self._values


class WatchlistUiIdentityTests(unittest.TestCase):
    def test_tab_registers_market_column_after_ticker(self):
        self.assertEqual(
            WatchlistTab.COLUMNS[:3],
            ("ticker", "market", "name"),
        )
        self.assertEqual(
            WatchlistTab.HEADINGS[:3],
            ("Ticker", "Rynek", "Spółka"),
        )

    def test_get_selected_identity_returns_market_and_ticker(self):
        tab = SimpleNamespace(
            tree=_TreeStub(
                ("bdx", "usa", "Becton Dickinson")
            ),
        )

        result = WatchlistTab.get_selected_identity(tab)

        self.assertEqual(result, ("USA", "BDX"))

    def test_legacy_get_selected_ticker_still_works(self):
        tab = SimpleNamespace(
            get_selected_identity=Mock(
                return_value=("GPW", "BDX")
            ),
        )

        result = WatchlistTab.get_selected_ticker(tab)

        self.assertEqual(result, "BDX")

    def test_enable_selected_uses_exact_identity(self):
        window = SimpleNamespace(
            watchlist_tab=SimpleNamespace(
                get_selected_identity=Mock(
                    return_value=("USA", "BDX")
                )
            ),
            refresh_watchlist=Mock(),
        )

        with patch(
            "app.ui.main_window.watchlist_service."
            "enable_by_identity",
            return_value=True,
        ) as enable:
            MainWindow.enable_selected_watch(window)

        enable.assert_called_once_with(
            market="USA",
            ticker="BDX",
        )
        window.refresh_watchlist.assert_called_once_with()

    def test_disable_selected_uses_exact_identity(self):
        window = SimpleNamespace(
            watchlist_tab=SimpleNamespace(
                get_selected_identity=Mock(
                    return_value=("GPW", "BDX")
                )
            ),
            refresh_watchlist=Mock(),
        )

        with patch(
            "app.ui.main_window.watchlist_service."
            "disable_by_identity",
            return_value=True,
        ) as disable:
            MainWindow.disable_selected_watch(window)

        disable.assert_called_once_with(
            market="GPW",
            ticker="BDX",
        )
        window.refresh_watchlist.assert_called_once_with()

    def test_delete_selected_uses_exact_identity(self):
        window = SimpleNamespace(
            watchlist_tab=SimpleNamespace(
                get_selected_identity=Mock(
                    return_value=("GPW", "BDX")
                )
            ),
            refresh_watchlist=Mock(),
        )

        with (
            patch(
                "app.ui.main_window.messagebox.askyesno",
                return_value=True,
            ),
            patch(
                "app.ui.main_window.watchlist_service."
                "delete_by_identity",
                return_value=True,
            ) as delete,
        ):
            MainWindow.delete_selected_watch(window)

        delete.assert_called_once_with(
            market="GPW",
            ticker="BDX",
        )
        window.refresh_watchlist.assert_called_once_with()

    def test_main_window_does_not_use_legacy_state_mutations(self):
        source = Path(
            "app/ui/main_window.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "enable_by_identity(",
            source,
        )
        self.assertIn(
            "disable_by_identity(",
            source,
        )
        self.assertIn(
            "delete_by_identity(",
            source,
        )


if __name__ == "__main__":
    unittest.main()
