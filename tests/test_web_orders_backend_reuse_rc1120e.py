from pathlib import Path
import unittest

class WebOrdersBackendReuseRC1120eTests(unittest.TestCase):
    def test_existing_routes_reused(self):
        source=Path("app/backend/routes/orders.py").read_text(encoding="utf-8")
        for marker in ('prefix="/api/v1/orders"','operation_id="orders.create"','operation_id="orders.update"','operation_id="orders.execute"','operation_id="orders.cancel"','operation_id="orders.delete"'):
            self.assertIn(marker,source)

    def test_service_is_authority(self):
        source=Path("app/core/services/pending_order_service.py").read_text(encoding="utf-8")
        for marker in ("def create_order(","def update_order(","def execute_order(","def cancel_order(","def delete_order(","reusable_reservation"):
            self.assertIn(marker,source)

if __name__=="__main__":
    unittest.main()
