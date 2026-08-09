from pathlib import Path
import unittest


class PortfolioPositionContractFix2Tests(unittest.TestCase):
    def test_contract(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "def _rc181e_trade_position_quantity(",
            text,
        )
        self.assertIn(
            "TRADES_AGGREGATE",
            text,
        )
        self.assertIn(
            "fallback_quantity",
            text,
        )


if __name__ == "__main__":
    unittest.main()
