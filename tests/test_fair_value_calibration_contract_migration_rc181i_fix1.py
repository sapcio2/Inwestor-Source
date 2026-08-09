from pathlib import Path
import unittest


class CalibrationContractMigrationFix1Tests(unittest.TestCase):
    def test_legacy_rerating_contract_tests_follow_calibration_contract(self):
        paths = [
            Path("tests/test_fair_value_rerating_guard_contract_rc180n_fix1.py"),
            Path("tests/test_fair_value_rerating_guard_rc180n_fix1.py"),
        ]

        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("[RERATING]", text)
            self.assertIn("[CALIBRATION]", text)

    def test_production_code_exposes_calibration_contract(self):
        text = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        self.assertIn("[CALIBRATION]", text)
        self.assertIn(
            "def _adaptive_sector_target_rc181i(",
            text,
        )

    def test_fix_does_not_remove_reliability_guard(self):
        text = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        self.assertIn(
            "_apply_fair_value_reliability_guard_rc181h",
            text,
        )


if __name__ == "__main__":
    unittest.main()
