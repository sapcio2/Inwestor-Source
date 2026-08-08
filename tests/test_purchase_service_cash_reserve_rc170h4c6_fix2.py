from pathlib import Path
import unittest


class PurchaseServiceCashReserveRC170h4c6Fix2Tests(unittest.TestCase):
    def test_purchase_service_uses_capital_settings(self):
        source = Path("app/core/services/purchase_service.py").read_text()
        self.assertIn("capital_settings(connection)", source)
        self.assertIn('capital_config["min_cash_reserve_pct"]', source)
        self.assertNotIn("reserve_pct=25.0", source)


if __name__ == "__main__":
    unittest.main()
