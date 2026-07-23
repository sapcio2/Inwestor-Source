import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.core.services.watchlist_service import WatchlistService


class WatchlistServiceTest(unittest.TestCase):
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
