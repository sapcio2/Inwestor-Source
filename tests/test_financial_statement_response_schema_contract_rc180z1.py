from pathlib import Path
import re, unittest

class FinancialStatementResponseSchemaContractTests(unittest.TestCase):
    def test_contract_fields(self):
        text = Path("app/backend/schemas.py").read_text(encoding="utf-8")
        m = re.search(
            r"(?ms)^class FinancialStatementItemResponse\(StrictModel\):\n"
            r"(?P<body>.*?)(?=^class \w)",
            text,
        )
        self.assertIsNotNone(m)
        body = m.group("body")
        for name in (
            "accounts_receivable",
            "gross_profit",
            "property_plant_equipment",
            "depreciation",
            "sga_expense",
            "income_from_continuing_operations",
        ):
            self.assertRegex(body, rf"(?m)^\s+{name}\s*:\s*float\s*\|\s*None")

if __name__ == "__main__":
    unittest.main()
