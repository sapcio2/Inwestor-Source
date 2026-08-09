from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_web_contract(self):
        js=Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        for token in (
            "function fairValueAuditCardsRC181j(",
            "fv-audit-grid",
            "Dlaczego takie Fair Value?",
            "Reliability Guard",
            "Confidence FV",
            "Szczegóły techniczne",
            "fairValueAuditCardsRC181j(p, models)",
        ):
            self.assertIn(token,js)
