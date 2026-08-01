from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.ui.dialogs.watchlist_columns_dialog import (
    WatchlistColumnsDialog,
)


class _Var:
    def __init__(self, value=False):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class WatchlistColumnsDialogTests(unittest.TestCase):
    def test_select_all_marks_every_column(self):
        dialog = SimpleNamespace(
            _variables={
                "ticker": _Var(False),
                "name": _Var(False),
            },
        )

        WatchlistColumnsDialog._select_all(dialog)

        self.assertTrue(dialog._variables["ticker"].get())
        self.assertTrue(dialog._variables["name"].get())

    def test_select_default_restores_initial_selection(self):
        dialog = SimpleNamespace(
            _selected={"ticker"},
            _variables={
                "ticker": _Var(False),
                "name": _Var(True),
            },
        )

        WatchlistColumnsDialog._select_default(dialog)

        self.assertTrue(dialog._variables["ticker"].get())
        self.assertFalse(dialog._variables["name"].get())

    def test_accept_preserves_column_order(self):
        dialog = SimpleNamespace(
            _columns=(
                ("ticker", "Ticker"),
                ("market", "Rynek"),
                ("name", "Spółka"),
            ),
            _variables={
                "ticker": _Var(True),
                "market": _Var(False),
                "name": _Var(True),
            },
            result=None,
            destroy=Mock(),
        )

        WatchlistColumnsDialog._accept(dialog)

        self.assertEqual(
            dialog.result,
            ("ticker", "name"),
        )
        dialog.destroy.assert_called_once_with()

    def test_accept_rejects_empty_selection(self):
        dialog = SimpleNamespace(
            _columns=(("ticker", "Ticker"),),
            _variables={"ticker": _Var(False)},
            result=None,
            destroy=Mock(),
        )

        with patch(
            "app.ui.dialogs.watchlist_columns_dialog."
            "messagebox.showwarning",
        ) as warning:
            WatchlistColumnsDialog._accept(dialog)

        warning.assert_called_once()
        dialog.destroy.assert_not_called()

    def test_cancel_returns_none(self):
        dialog = SimpleNamespace(
            result=("ticker",),
            destroy=Mock(),
        )

        WatchlistColumnsDialog._cancel(dialog)

        self.assertIsNone(dialog.result)
        dialog.destroy.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
