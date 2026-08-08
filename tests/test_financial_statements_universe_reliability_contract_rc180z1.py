from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_contract(self):
        api=Path("app/frontend/api.js").read_text(encoding="utf-8")
        app=Path("app/frontend/app.js").read_text(encoding="utf-8")
        front=Path("app/frontend/financial_statements.js").read_text(encoding="utf-8")
        self.assertIn("function importFinancialStatementsCoverageBatch(",api)
        self.assertIn("importFinancialStatementsCoverageBatch",app)
        self.assertIn("importCoverage: importFinancialStatementsCoverageBatch",app)
        self.assertIn("this.api.importCoverage({",front)
        self.assertIn("const batchSize=5",front)
        self.assertNotIn("const result = await this.api.importUniverse();",front)
if __name__=="__main__": unittest.main()
