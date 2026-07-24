import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.core.services.watchlist_service import WatchlistService


class WatchlistServiceTest(unittest.TestCase):
    def test_get_markets(self):
        service = WatchlistService()

        connection = MagicMock()
        connection.execute.return_value.fetchall.return_value = [
            {"market": "GPW"},
            {"market": "USA"},
            {"market": "XETRA"},
        ]

        with patch(
            "app.core.services.watchlist_service.connect",
            return_value=connection,
        ):
            result = service.get_markets()

        self.assertEqual(
            result,
            ["GPW", "USA", "XETRA"],
        )
        connection.execute.assert_called_once()
        connection.close.assert_called_once()

    def test_count_actionable_signals(self):
        service = WatchlistService()

        items = [
            SimpleNamespace(signal="KUP1"),
            SimpleNamespace(signal="KUP2"),
            SimpleNamespace(signal="CZEKAJ"),
            SimpleNamespace(signal="BRAK KURSU"),
            SimpleNamespace(signal="SPRZEDAJ"),
        ]

        with patch.object(
            service,
            "get_items",
            return_value=items,
        ) as get_items:
            result = service.count_actionable_signals()

        self.assertEqual(result, 3)
        get_items.assert_called_once_with(enabled_only=True)


if __name__ == "__main__":
    unittest.main()
