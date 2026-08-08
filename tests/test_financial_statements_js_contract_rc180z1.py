from pathlib import Path
import unittest

class FinancialStatementsJsContractTests(unittest.TestCase):
    def test_financial_statements_view_still_has_import_universe_once(self):
        text = Path("app/frontend/financial_statements.js").read_text(
            encoding="utf-8"
        )
        self.assertEqual(text.count("async importUniverse()"), 1)

    def test_api_wiring_is_still_present(self):
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")
        api = Path("app/frontend/api.js").read_text(encoding="utf-8")
        self.assertIn(
            "importCoverage: importFinancialStatementsCoverageBatch",
            app,
        )
        self.assertIn(
            "function importFinancialStatementsCoverageBatch(",
            api,
        )

if __name__ == "__main__":
    unittest.main()
