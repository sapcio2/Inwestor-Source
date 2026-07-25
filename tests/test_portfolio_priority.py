import unittest

from app.core.services.portfolio_priority import (
    PortfolioPriority,
    normalize_portfolio_priority,
)


class PortfolioPriorityTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(
            PortfolioPriority.GENERAL,
            "GENERAL",
        )
        self.assertEqual(
            PortfolioPriority.BUY,
            "BUY",
        )
        self.assertEqual(
            PortfolioPriority.WATCH,
            "WATCH",
        )
        self.assertEqual(
            PortfolioPriority.REDUCE,
            "REDUCE",
        )
        self.assertEqual(
            PortfolioPriority.RISK,
            "RISK",
        )

    def test_normalize_known_values(self):
        self.assertEqual(
            normalize_portfolio_priority("general"),
            PortfolioPriority.GENERAL,
        )
        self.assertEqual(
            normalize_portfolio_priority(" BUY "),
            PortfolioPriority.BUY,
        )
        self.assertEqual(
            normalize_portfolio_priority("watch"),
            PortfolioPriority.WATCH,
        )
        self.assertEqual(
            normalize_portfolio_priority("reduce"),
            PortfolioPriority.REDUCE,
        )
        self.assertEqual(
            normalize_portfolio_priority("risk"),
            PortfolioPriority.RISK,
        )

    def test_empty_value_uses_default(self):
        self.assertEqual(
            normalize_portfolio_priority(None),
            PortfolioPriority.GENERAL,
        )

    def test_unknown_value_uses_default(self):
        self.assertEqual(
            normalize_portfolio_priority("UNKNOWN"),
            PortfolioPriority.GENERAL,
        )

    def test_custom_default(self):
        self.assertEqual(
            normalize_portfolio_priority(
                "",
                default=PortfolioPriority.WATCH,
            ),
            PortfolioPriority.WATCH,
        )


if __name__ == "__main__":
    unittest.main()
