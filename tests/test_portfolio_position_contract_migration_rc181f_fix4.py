from pathlib import Path
import unittest


class PortfolioPositionContractMigrationFix4Tests(unittest.TestCase):
    def test_old_trade_aggregate_contract_is_removed(self):
        text = Path(
            "tests/test_portfolio_position_detection_contract_rc181e_fix2.py"
        ).read_text(encoding="utf-8")

        self.assertNotIn(
            "TRADES_AGGREGATE",
            text,
        )
        self.assertIn(
            "VALUED_POSITIONS_AGGREGATE",
            text,
        )


if __name__ == "__main__":
    unittest.main()
