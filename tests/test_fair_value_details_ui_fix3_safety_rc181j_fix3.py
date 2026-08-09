from pathlib import Path
import unittest


class FairValueDetailsUIFix3SafetyTests(unittest.TestCase):
    def test_fix_is_test_only_contract_migration(self):
        js = Path(
            "app/frontend/market_intelligence.js"
        ).read_text(encoding="utf-8")
        css = Path(
            "app/frontend/styles.css"
        ).read_text(encoding="utf-8")

        self.assertIn("fairValueAuditCardsRC181j", js)
        self.assertIn("RC1.8.1j FIX1 layout cleanup", css)

    def test_audit_cards_semantics_remain(self):
        js = Path(
            "app/frontend/market_intelligence.js"
        ).read_text(encoding="utf-8")

        for token in (
            "Kalibracja",
            "Reliability Guard",
            "DCF",
            "Comparables",
            "Confidence FV",
            "Szczegóły techniczne",
        ):
            self.assertIn(token, js)


if __name__ == "__main__":
    unittest.main()
