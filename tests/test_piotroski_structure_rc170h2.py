from pathlib import Path
import unittest


class PiotroskiStructureRC170h2Tests(unittest.TestCase):
    def test_stage_is_backend_only(self):
        module = Path("app/backend/piotroski.py").read_text()
        foundation = Path("app/backend/financial_health.py").read_text()

        self.assertIn("def piotroski_f_score", module)
        self.assertIn("load_statement_pair", module)
        self.assertIn("F1_ROA_POSITIVE", module)
        self.assertIn("F9_ASSET_TURNOVER_UP", module)
        self.assertIn("MODEL_REQUIREMENTS", foundation)

    def test_all_nine_codes_are_unique(self):
        module = Path("app/backend/piotroski.py").read_text()
        codes = [
            "F1_ROA_POSITIVE",
            "F2_CFO_POSITIVE",
            "F3_DELTA_ROA",
            "F4_CFO_GT_NET_INCOME",
            "F5_LEVERAGE_DOWN",
            "F6_LIQUIDITY_UP",
            "F7_NO_DILUTION",
            "F8_GROSS_MARGIN_UP",
            "F9_ASSET_TURNOVER_UP",
        ]
        for code in codes:
            self.assertEqual(module.count(f'code="{code}"'), 1)


if __name__ == "__main__":
    unittest.main()
