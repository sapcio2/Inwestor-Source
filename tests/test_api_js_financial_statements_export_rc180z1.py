from pathlib import Path
import unittest

class ApiJsFinancialStatementsExportTests(unittest.TestCase):
    def test_coverage_batch_is_exported_once(self):
        text = Path("app/frontend/api.js").read_text(encoding="utf-8")
        self.assertEqual(text.count("function importFinancialStatementsCoverageBatch("), 1)
        export_start = text.index("export {")
        self.assertIn("importFinancialStatementsCoverageBatch", text[export_start:])

if __name__ == "__main__":
    unittest.main()
