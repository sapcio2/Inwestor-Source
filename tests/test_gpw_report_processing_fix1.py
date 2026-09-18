import unittest
from pathlib import Path

class GPWReportProcessingFix1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=Path("app/services/report_center.py").read_text(encoding="utf-8")
    def block(self):
        a=self.s.index("# GPW_REPORT_PROCESSING_FIX1:")
        b=self.s.index('item["has_financial_statement"]',a)
        return self.s[a:b]
    def test_publication_before_fallback(self):
        b=self.block()
        self.assertLess(b.index('get_report_publication('),b.index('_gpw_official_statement_from_overrides('))
    def test_requires_publication(self):
        self.assertIn('and item["publication"]',self.block())
    def test_not_exact_event_type(self):
        self.assertNotIn('== "RAPORT — WYNIKI"',self.block())
    def test_due_or_past_only(self):
        self.assertIn('<= today',self.block())
if __name__=="__main__": unittest.main()
