from pathlib import Path
import unittest


class FairValueDataQualityConfidenceContractTests(unittest.TestCase):
    def test_confidence_guard_is_wired_without_fair_value_cap(self):
        text = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        self.assertIn("_apply_data_quality_confidence_guard", text)
        self.assertIn("annual_statement_count=annual_statement_count", text)
        self.assertIn("history_cap=60", text)
        self.assertIn("history_cap=70", text)
        self.assertIn("history_cap=82", text)
        self.assertIn("history_cap=95", text)
        self.assertIn("[CONFIDENCE]", text)
        self.assertNotIn("fair_value_cap", text)
        self.assertNotIn("price*2", text.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
