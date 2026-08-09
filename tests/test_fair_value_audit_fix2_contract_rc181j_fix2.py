from pathlib import Path
import unittest


class FairValueAuditFix2ContractTests(unittest.TestCase):
    def test_audit_cards_remain_intact(self):
        text = Path("app/frontend/market_intelligence.js").read_text(
            encoding="utf-8"
        )
        for token in (
            "fairValueAuditCardsRC181j",
            "Dlaczego takie Fair Value?",
            "Kalibracja",
            "Reliability Guard",
            "DCF",
            "Comparables",
            "Confidence FV",
            "Szczegóły techniczne",
        ):
            self.assertIn(token, text)

    def test_fix_does_not_touch_backend_contract(self):
        text = Path("app/frontend/market_intelligence.js").read_text(
            encoding="utf-8"
        )
        self.assertIn("proposal?.warnings", text)
        self.assertIn("proposal?.confidence_score", text)


if __name__ == "__main__":
    unittest.main()
