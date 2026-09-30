import unittest
from pathlib import Path

class PepPolenergiaFix1BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = Path("app/services/report_center.py").read_text(encoding="utf-8")
        start = cls.text.index("def _financial_statement_summary")
        end = cls.text.find("\ndef ", start + 4)
        cls.block = cls.text[start:] if end < 0 else cls.text[start:end]

    def test_market_is_optional(self):
        self.assertIn("market: str | None = None", self.block)

    def test_optional_market_sql_keeps_market_filter(self):
        self.assertIn("WHERE (? = '' OR UPPER(TRIM(market)) = ?)", self.block)
        self.assertIn("AND UPPER(TRIM(ticker)) = ?", self.block)

    def test_report_center_passes_market(self):
        build = self.text[self.text.index("def build_report_center"):]
        self.assertIn('market=str(item.get("market") or "")', build)

if __name__ == "__main__":
    unittest.main()
