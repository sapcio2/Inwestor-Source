from pathlib import Path
import unittest


class HardVsSoftAvoidContractFix3Tests(unittest.TestCase):
    def test_guard_supports_preserve_existing_avoid_switch(self):
        text = Path("app/backend/decision_pipeline_guard.py").read_text(encoding="utf-8")
        self.assertIn("preserve_existing_avoid: bool = True", text)
        self.assertIn('if priority == "AVOID" and preserve_existing_avoid:', text)

    def test_prioritization_allows_soft_avoid_override(self):
        text = Path("app/backend/composite_rating_prioritization.py").read_text(encoding="utf-8")
        self.assertIn("preserve_existing_avoid=False", text)

    def test_action_queue_keeps_default_preserve_behavior(self):
        text = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn("apply_decision_pipeline_guard(", text)
        self.assertNotIn("preserve_existing_avoid=False", text)

    def test_decision_details_keeps_default_preserve_behavior(self):
        text = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn("apply_decision_pipeline_guard(", text)
        self.assertNotIn("preserve_existing_avoid=False", text)


if __name__ == "__main__":
    unittest.main()
