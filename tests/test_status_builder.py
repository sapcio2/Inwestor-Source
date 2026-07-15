"""Testy StatusBuilder."""

import unittest

from app.intelligence.status_builder import StatusBuilder
from app.intelligence.status_item import StatusItem


class StatusBuilderTests(unittest.TestCase):

    def test_returns_status_items(self):
        builder = StatusBuilder()

        items = builder.build()

        self.assertGreaterEqual(len(items), 1)

        for item in items:
            self.assertIsInstance(item, StatusItem)


if __name__ == "__main__":
    unittest.main()
