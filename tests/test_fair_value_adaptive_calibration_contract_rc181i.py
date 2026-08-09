from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_new_calibration_is_used_by_three_multiple_models(self):
        text = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        self.assertIn("def _adaptive_sector_target_rc181i(", text)
        self.assertGreaterEqual(text.count("_adaptive_sector_target_rc181i("), 4)
        self.assertIn("kalibracja sektora", text)
        self.assertIn("[CALIBRATION]", text)

    def test_reliability_guard_remains(self):
        text = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        self.assertIn("_apply_fair_value_reliability_guard_rc181h", text)
