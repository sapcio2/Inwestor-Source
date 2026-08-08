from pathlib import Path
import unittest

class FinancialStatementsJsSyntaxRepairTests(unittest.TestCase):
    def setUp(self):
        self.text = Path("app/frontend/financial_statements.js").read_text(
            encoding="utf-8"
        )

    def section(self):
        start = self.text.index("async importUniverse()")
        end = self.text.index("\ngrowthMetric(item, metricName)", start)
        return self.text[start:end]

    def test_import_universe_is_real_multiline_javascript(self):
        section = self.section()
        self.assertNotIn(r"async importUniverse() {\n", section)
        self.assertNotIn(r"\n", section)
        self.assertIn('const batchSize = 5;', section)
        self.assertIn('this.api.importCoverage({', section)
        self.assertIn('await new Promise((resolve) => setTimeout(resolve, 150));', section)

    def test_resumable_behavior_is_preserved(self):
        section = self.section()
        self.assertIn("skipRecentHours: 24", section)
        self.assertIn("zapisany postęp zostanie zachowany", section)
        self.assertIn("remaining <= 0 || processed <= 0", section)

if __name__ == "__main__":
    unittest.main()
