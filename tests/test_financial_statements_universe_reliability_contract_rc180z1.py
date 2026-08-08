import re
import unittest
from pathlib import Path


class FinancialStatementsUniverseReliabilityContractRC180z1Tests(unittest.TestCase):
    def test_contract(self):
        front = Path("app/frontend/financial_statements.js").read_text(
            encoding="utf-8"
        )

        self.assertRegex(front, r"const\s+batchSize\s*=\s*5\s*;?")
        self.assertIn("this.api.importCoverage", front)
        self.assertRegex(front, r"while\s*\(\s*true\s*\)")
        self.assertRegex(front, r"remaining\s*<=\s*0")
        self.assertRegex(front, r"processed\s*<=\s*0")


if __name__ == "__main__":
    unittest.main()
