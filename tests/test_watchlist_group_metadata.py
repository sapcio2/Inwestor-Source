import unittest

from app.core.services.watchlist_service import WatchlistService


class WatchlistGroupMetadataTests(unittest.TestCase):

    def test_index_groups_are_recognized(self):
        cases = {
            "WIG20": "WIG20",
            "mWIG40": "MWIG40",
            "sWIG80": "SWIG80",
            "S&P500": "S&P500",
            "NASDAQ100": "NASDAQ100",
        }

        for group_name, expected in cases.items():
            with self.subTest(group_name=group_name):
                self.assertEqual(
                    WatchlistService._index_name_for_group(
                        group_name
                    ),
                    expected,
                )

    def test_non_index_groups_return_empty_value(self):
        for group_name in (
            "Dividend",
            "Technology",
            "",
        ):
            with self.subTest(group_name=group_name):
                self.assertEqual(
                    WatchlistService._index_name_for_group(
                        group_name
                    ),
                    "",
                )

    def test_group_name_is_normalized(self):
        self.assertEqual(
            WatchlistService._index_name_for_group(
                "  s&p500  "
            ),
            "S&P500",
        )


if __name__ == "__main__":
    unittest.main()
