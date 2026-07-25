from __future__ import annotations

import unittest

from app.decision.purchase_levels import (
    PurchaseLevels,
    calculate_purchase_levels,
)


class PurchaseLevelsTests(unittest.TestCase):

    def test_standard_strategy(self):
        levels = calculate_purchase_levels(100)

        self.assertEqual(
            levels,
            PurchaseLevels(
                buy1=95.0,
                buy2=90.0,
                buy3=80.0,
            ),
        )

    def test_custom_margin(self):
        levels = calculate_purchase_levels(
            200,
            margin_of_safety=0.30,
        )

        self.assertEqual(levels.buy3, 140.0)
        self.assertEqual(levels.buy2, 170.0)
        self.assertEqual(levels.buy1, 185.0)

    def test_invalid_fair_value(self):
        with self.assertRaises(ValueError):
            calculate_purchase_levels(0)

    def test_invalid_margin(self):
        with self.assertRaises(ValueError):
            calculate_purchase_levels(
                100,
                margin_of_safety=1.2,
            )

    def test_unknown_strategy(self):
        with self.assertRaises(ValueError):
            calculate_purchase_levels(
                100,
                strategy="growth",
            )


if __name__ == "__main__":
    unittest.main()
