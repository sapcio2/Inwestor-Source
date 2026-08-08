from pathlib import Path
import unittest


class LegacyPayloadCompatibilityContractFix2Tests(unittest.TestCase):
    def test_guard_is_conditional_on_explicit_quality_field(self):
        queue = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('has_data_quality = "data_quality_status" in item', queue)
        self.assertIn("if has_data_quality:", queue)
        self.assertIn("apply_decision_pipeline_guard(", queue)

    def test_legacy_default_does_not_force_insufficient(self):
        queue = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('data_quality_status = ""', queue)
        self.assertIn('data_quality_label = ""', queue)
        self.assertIn('data_quality_reason = ""', queue)
        self.assertIn("decision_ready = True", queue)

    def test_historical_mapping_remains_intact(self):
        text = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('"TOP_PICK": ("ANALYZE_NOW", 1)', text)
        self.assertIn('"WATCH": ("REVIEW", 2)', text)
        self.assertIn('"WAIT": ("MONITOR", 3)', text)
        self.assertIn('"AVOID": ("SKIP", 4)', text)


if __name__ == "__main__":
    unittest.main()
