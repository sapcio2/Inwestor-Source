from pathlib import Path
import unittest

class ApiJsFinancialStatementsSyntaxRepairTests(unittest.TestCase):
    def setUp(self):
        self.text = Path("app/frontend/api.js").read_text(encoding="utf-8")

    def section(self):
        start = self.text.index("function importFinancialStatementsUniverse()")
        end = self.text.index("\nfunction getFundamentals()", start)
        return self.text[start:end]

    def test_no_literal_newline_escape_between_functions(self):
        self.assertNotIn(r"\nfunction importFinancialStatementsCoverageBatch", self.section())

    def test_no_python_style_escaped_object_keys(self):
        section = self.section()
        for bad in (r"market\:", r"limit\:", r"min\_annual\_reports", r"skip\_recent\_hours"):
            self.assertNotIn(bad, section)

    def test_coverage_function_has_normal_javascript_object_keys(self):
        section = self.section()
        self.assertIn('market: String(market || "")', section)
        self.assertIn("limit: String(limit)", section)
        self.assertIn("min_annual_reports: String(minAnnualReports)", section)
        self.assertIn("skip_recent_hours: String(skipRecentHours)", section)
        self.assertIn("/financial-statements/import-coverage?", section)

if __name__ == "__main__":
    unittest.main()
