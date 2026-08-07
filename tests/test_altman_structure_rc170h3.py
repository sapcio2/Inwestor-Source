from pathlib import Path
import unittest


class AltmanStructureRC170h3Tests(unittest.TestCase):
    def test_stage_is_backend_only_and_uses_foundation(self):
        module = Path("app/backend/altman.py").read_text()
        self.assertIn("from app.backend.financial_health import load_statement_pair", module)
        self.assertIn("PUBLIC_MANUFACTURING_ORIGINAL", module)
        self.assertIn("X1_WORKING_CAPITAL_TO_ASSETS", module)
        self.assertIn("X5_SALES_TO_ASSETS", module)

    def test_classic_coefficients_are_present(self):
        module = Path("app/backend/altman.py").read_text()
        for coefficient in ("1.2", "1.4", "3.3", "0.6", "1.0"):
            self.assertIn(f"coefficient={coefficient}", module)


if __name__ == "__main__":
    unittest.main()
