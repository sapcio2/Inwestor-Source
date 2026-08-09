from pathlib import Path
import unittest


class FairValueDetailsUIContractMigrationFix3Tests(unittest.TestCase):
    def test_legacy_test_uses_audit_technical_contract(self):
        text = Path(
            "tests/test_fair_value_details_ui_repair_rc180n_fix3.py"
        ).read_text(encoding="utf-8")

        self.assertNotIn("operation-message-warning", text)
        self.assertIn("fv-audit-technical", text)
        self.assertIn("Szczegóły techniczne", text)

    def test_production_ui_exposes_new_contract(self):
        text = Path(
            "app/frontend/market_intelligence.js"
        ).read_text(encoding="utf-8")

        self.assertIn("fv-audit-technical", text)
        self.assertIn("Szczegóły techniczne", text)
        self.assertIn("fairValueAuditCardsRC181j", text)


if __name__ == "__main__":
    unittest.main()
