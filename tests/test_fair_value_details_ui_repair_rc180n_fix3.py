from pathlib import Path
import unittest

class FairValueDetailsUIRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")

    def test_details_lookup_is_case_insensitive(self):
        self.assertIn('const norm=v=>String(v??"").trim().toUpperCase();', self.text)
        self.assertIn('norm(x.market)===wantedMarket', self.text)
        self.assertIn('norm(x.ticker)===wantedTicker', self.text)

    def test_details_show_active_and_auto_fair_value(self):
        self.assertIn('Fair Value aktywne', self.text)
        self.assertIn('Propozycja AUTO', self.text)
        self.assertIn('Potencjał', self.text)
        self.assertIn('Confidence:', self.text)

    def test_details_show_models_and_warnings(self):
        self.assertIn('fv-model-grid', self.text)
        self.assertIn('p?.warnings', self.text)
        self.assertIn('fv-audit-technical', self.text)
        self.assertIn('Szczegóły techniczne', self.text)

    def test_details_are_inline_instead_of_bottom_panel(self):
        self.assertIn('mi-inline-details-row', self.text)
        self.assertIn('insertAdjacentElement("afterend",detailsRow)', self.text)
        self.assertNotIn('scrollIntoView', self.text)

if __name__ == "__main__":
    unittest.main()
