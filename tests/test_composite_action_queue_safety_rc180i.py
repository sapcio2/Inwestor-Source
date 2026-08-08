from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_no_order_mutations_in_queue_service(self):
        source=Path("app/backend/composite_action_queue.py").read_text()
        self.assertIn('"automatic_trading": False',source)
        for forbidden in ("order_create(","order_execute(","PendingOrderService(","orders.create"):
            self.assertNotIn(forbidden,source)
