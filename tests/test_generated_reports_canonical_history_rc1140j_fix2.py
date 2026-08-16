from pathlib import Path
import unittest

class GeneratedReportsCanonicalHistoryRC1140jFix2Tests(unittest.TestCase):
    def test_reports_tab_uses_canonical_history_helper(self):
        text = Path("app/ui/reports_tab.py").read_text(encoding="utf-8")
        self.assertIn("generated_report_history,", text)
        self.assertIn("rows = generated_report_history(", text)

        start = text.index("def refresh_history")
        section = text[start:start + 1200]

        self.assertNotIn("FROM generated_reports", section)
        self.assertIn("limit=200", section)

    def test_daily_reports_exposes_history_helper(self):
        text = Path("app/services/daily_reports.py").read_text(encoding="utf-8")
        self.assertIn("def generated_report_history(", text)
        self.assertIn("generated_report_owners", text)

if __name__ == "__main__":
    unittest.main()
