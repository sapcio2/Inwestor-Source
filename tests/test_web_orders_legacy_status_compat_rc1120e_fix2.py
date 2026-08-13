from pathlib import Path
import unittest


class WebOrdersLegacyStatusCompatibilityRC1120eFix2Tests(unittest.TestCase):
    def test_orders_status_keeps_legacy_class(self):
        text = Path("app/frontend/orders.js").read_text(encoding="utf-8")
        self.assertIn("order-status-${status.toLowerCase()}", text)

    def test_current_status_class_is_preserved(self):
        text = Path("app/frontend/orders.js").read_text(encoding="utf-8")
        self.assertIn("status-${esc(status.toLowerCase())}", text)

    def test_no_order_logic_changed(self):
        text = Path("app/frontend/orders.js").read_text(encoding="utf-8")
        for marker in (
            "await this.runAction(() => executeOrder(item.id))",
            "await this.runAction(() => cancelOrder(item.id))",
            "await this.runAction(() => deleteOrder(item.id))",
        ):
            self.assertIn(marker, text)


if __name__ == "__main__":
    unittest.main()
