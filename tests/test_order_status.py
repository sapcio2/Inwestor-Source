import unittest

from app.core.services.order_status import (
    OrderStatus,
    is_active_order,
    is_finished_order,
    is_known_order_status,
    is_open_order,
    normalize_order_status,
)


class OrderStatusTests(unittest.TestCase):
    def test_normalize_order_status(self):
        self.assertEqual(
            normalize_order_status(" active "),
            OrderStatus.ACTIVE,
        )
        self.assertEqual(
            normalize_order_status(None),
            "",
        )

    def test_active_order_is_open(self):
        self.assertTrue(is_active_order("ACTIVE"))
        self.assertTrue(is_active_order(" active "))
        self.assertTrue(is_open_order(OrderStatus.ACTIVE))

    def test_finished_orders(self):
        self.assertTrue(
            is_finished_order(OrderStatus.EXECUTED)
        )
        self.assertTrue(
            is_finished_order(OrderStatus.CANCELLED)
        )
        self.assertFalse(
            is_finished_order(OrderStatus.ACTIVE)
        )

    def test_known_statuses(self):
        for status in (
            OrderStatus.ACTIVE,
            OrderStatus.EXECUTED,
            OrderStatus.CANCELLED,
        ):
            with self.subTest(status=status):
                self.assertTrue(
                    is_known_order_status(status)
                )

        self.assertFalse(
            is_known_order_status("PARTIAL")
        )
        self.assertFalse(
            is_known_order_status("")
        )


if __name__ == "__main__":
    unittest.main()
