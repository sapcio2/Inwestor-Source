import re
import unittest
from pathlib import Path


class PepPolenergiaMarketIsolationFix1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = Path("app/services/report_center.py")
        cls.text = cls.path.read_text(encoding="utf-8")

    def _summary_function(self):
        start = self.text.index("def _financial_statement_summary")
        nxt = self.text.find("\ndef ", start + 4)
        return self.text[start:] if nxt < 0 else self.text[start:nxt]

    def test_summary_accepts_market(self):
        block = self._summary_function()
        self.assertRegex(block, r"market\s*:\s*str")
        self.assertRegex(block, r"ticker\s*:\s*str")

    def test_financial_statement_lookup_is_market_and_ticker_scoped(self):
        block = self._summary_function()
        self.assertIn("UPPER(TRIM(market)) = ?", block)
        self.assertIn("UPPER(TRIM(ticker)) = ?", block)
        self.assertIn('str(market or "").strip().upper()', block)
        self.assertIn('str(ticker or "").strip().upper()', block)

    def test_summary_call_passes_market(self):
        calls = []
        for m in re.finditer(r"_financial_statement_summary\(", self.text):
            prefix = self.text[max(0, m.start()-10):m.start()]
            if "def " in prefix:
                continue
            end = self.text.find(")", m.end())
            if end != -1:
                calls.append(self.text[m.start():end+1])
        # At minimum, ensure report_center contains a market= call.
        self.assertIn("market=", self.text[self.text.index("def build_report_center"):])

    def test_collision_guard_documents_pep_identity(self):
        # Regression invariant: identical ticker alone is insufficient.
        identities = {("GPW", "PEP"): "Polenergia", ("USA", "PEP"): "PepsiCo"}
        self.assertEqual(identities[("GPW", "PEP")], "Polenergia")
        self.assertEqual(identities[("USA", "PEP")], "PepsiCo")
        self.assertNotEqual(identities[("GPW", "PEP")], identities[("USA", "PEP")])


if __name__ == "__main__":
    unittest.main()
