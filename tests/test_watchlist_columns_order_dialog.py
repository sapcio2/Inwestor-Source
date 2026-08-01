from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from app.ui.dialogs.watchlist_columns_dialog import WatchlistColumnsDialog


class _Var:
    def __init__(self, value=False):
        self.value = value
    def get(self):
        return self.value
    def set(self, value):
        self.value = value


class WatchlistColumnsOrderDialogTests(unittest.TestCase):
    def test_move_up(self):
        result, index = WatchlistColumnsDialog.move_item(
            (("a", "A"), ("b", "B"), ("c", "C")), 1, -1
        )
        self.assertEqual(result, (("b", "B"), ("a", "A"), ("c", "C")))
        self.assertEqual(index, 0)

    def test_move_down(self):
        result, index = WatchlistColumnsDialog.move_item(
            (("a", "A"), ("b", "B"), ("c", "C")), 1, 1
        )
        self.assertEqual(result, (("a", "A"), ("c", "C"), ("b", "B")))
        self.assertEqual(index, 2)

    def test_boundary_is_safe(self):
        values = (("a", "A"), ("b", "B"))
        result, index = WatchlistColumnsDialog.move_item(values, 0, -1)
        self.assertEqual(result, values)
        self.assertEqual(index, 0)

    def test_accept_returns_current_order(self):
        dialog = SimpleNamespace(
            _columns=[("name", "Spółka"), ("ticker", "Ticker"), ("status", "Status")],
            _variables={"name": _Var(True), "ticker": _Var(True), "status": _Var(False)},
            result=None,
            destroy=Mock(),
        )
        WatchlistColumnsDialog._accept(dialog)
        self.assertEqual(dialog.result, ("name", "ticker"))
        dialog.destroy.assert_called_once_with()

    def test_accept_rejects_empty(self):
        dialog = SimpleNamespace(
            _columns=[("ticker", "Ticker")],
            _variables={"ticker": _Var(False)},
            result=None,
            destroy=Mock(),
        )
        with patch(
            "app.ui.dialogs.watchlist_columns_dialog.messagebox.showwarning"
        ) as warning:
            WatchlistColumnsDialog._accept(dialog)
        warning.assert_called_once()
        dialog.destroy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
