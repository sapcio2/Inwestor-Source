from pathlib import Path
import unittest

class Contract(unittest.TestCase):
    def test_wiring(self):
        t=Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn("_rc181d_evidence_context(self, market, ticker)", t)
        self.assertIn("market_context=market_context,", t)
        self.assertIn("portfolio_context=portfolio_context,", t)
