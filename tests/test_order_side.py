from __future__ import annotations

import unittest

from app.core.services.order_side import OrderSide, normalize_order_side


class OrderSideTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(OrderSide.BUY, "BUY")
        self.assertEqual(OrderSide.SELL, "SELL")

    def test_normalize_buy_values(self):
        for value in ("BUY", "buy", " B ", "kup", "kupno"):
            with self.subTest(value=value):
                self.assertEqual(normalize_order_side(value), OrderSide.BUY)

    def test_normalize_sell_values(self):
        for value in ("SELL", "sell", " S ", "sprzedaj", "sprzedaż", "sprzedaz"):
            with self.subTest(value=value):
                self.assertEqual(normalize_order_side(value), OrderSide.SELL)

    def test_unknown_value_uses_default(self):
        self.assertEqual(normalize_order_side("UNKNOWN"), OrderSide.BUY)
        self.assertEqual(
            normalize_order_side("UNKNOWN", default=OrderSide.SELL),
            OrderSide.SELL,
        )

    def test_empty_value_uses_default(self):
        self.assertEqual(normalize_order_side(None), OrderSide.BUY)
        self.assertEqual(normalize_order_side(""), OrderSide.BUY)


if __name__ == "__main__":
    unittest.main()
