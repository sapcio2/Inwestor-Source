"""Testy PortfolioBuilder."""

import unittest

from app.intelligence.builders.portfolio_builder import PortfolioBuilder
from app.intelligence.status_item import StatusItem


class PortfolioBuilderTests(unittest.TestCase):

    def test_returns_status_items(self):
        builder = PortfolioBuilder()

        items = builder.build()

        self.assertEqual(len(items), 2)

        for item in items:
            self.assertIsInstance(item, StatusItem)

    def test_contains_portfolio_information(self):
        builder = PortfolioBuilder()

        items = builder.build()

        self.assertEqual(items[0].title, "Portfel")
        self.assertIn("Wartość portfela", items[0].message)


if __name__ == "__main__":
    unittest.main()
