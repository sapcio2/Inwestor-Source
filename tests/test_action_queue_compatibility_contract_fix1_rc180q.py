from pathlib import Path
import unittest


class ActionQueueCompatibilityContractFix1Tests(unittest.TestCase):
    def test_avoid_is_excluded_from_quality_override(self):
        text = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('has_data_quality = "data_quality_status" in item', text)
        self.assertIn('if has_data_quality and priority != "AVOID":', text)
        self.assertIn('data_quality_status == "INSUFFICIENT"', text)
        self.assertIn('data_quality_status == "LOW"', text)

    def test_historical_skip_mapping_remains(self):
        text = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('"AVOID": ("SKIP", 4)', text)
        self.assertIn('if queue_action == "SKIP" and not include_avoid:', text)

    def test_automatic_trading_remains_off(self):
        text = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('"automatic_trading": False', text)


if __name__ == "__main__":
    unittest.main()
