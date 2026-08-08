from pathlib import Path
import unittest


class ActionQueueCompatibilityContractFix1Tests(unittest.TestCase):
    def test_avoid_is_excluded_from_quality_override(self):
        queue = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        guard = Path("app/backend/decision_pipeline_guard.py").read_text(encoding="utf-8")
        self.assertIn("apply_decision_pipeline_guard", queue)
        self.assertIn('if priority == "AVOID" and preserve_existing_avoid:', guard)
        self.assertIn('queue = "SKIP"', guard)
        self.assertIn('quality["data_quality_status"] == "INSUFFICIENT"', guard)
        self.assertIn('quality["data_quality_status"] == "LOW"', guard)

    def test_historical_skip_mapping_remains(self):
        text = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('"AVOID": ("SKIP", 4)', text)
        self.assertIn('if queue_action == "SKIP" and not include_avoid:', text)

    def test_automatic_trading_remains_off(self):
        text = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('"automatic_trading": False', text)


if __name__ == "__main__":
    unittest.main()
