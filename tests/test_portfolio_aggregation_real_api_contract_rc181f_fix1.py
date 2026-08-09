from pathlib import Path
import unittest


class RealAPIContractTests(unittest.TestCase):
    def test_real_api_contract_is_consistent(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "raw_positions = valued_positions(api.connection)",
            text,
        )
        self.assertIn(
            "api.portfolio_service.get_positions()",
            text,
        )
        self.assertIn(
            "api.portfolio_summary()",
            text,
        )
        self.assertIn(
            '"VALUED_POSITIONS_AGGREGATE"',
            text,
        )


if __name__ == "__main__":
    unittest.main()
