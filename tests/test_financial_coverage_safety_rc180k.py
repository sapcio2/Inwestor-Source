from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_feature_does_not_touch_orders_or_trading(self):
        files = [
            Path("app/backend/financial_statements.py").read_text(),
            Path("app/frontend/app.js").read_text(),
        ]
        backend_fragment = files[0][files[0].find("def import_financial_statements_coverage"):]
        backend_fragment = backend_fragment[:backend_fragment.find("def import_financial_statements_universe")]
        for forbidden in ("PendingOrderService", "order_create(", "order_execute(", "automatic_trading"):
            self.assertNotIn(forbidden, backend_fragment)
