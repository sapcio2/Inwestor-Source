from pathlib import Path
import unittest

class InlineFairValueDetailsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")

    def test_details_are_inserted_inline(self):
        self.assertIn('mi-inline-details-row', self.text)
        self.assertIn('insertAdjacentElement("afterend",detailsRow)', self.text)
        self.assertIn('cell.colSpan=10', self.text)

    def test_click_toggles_inline_row(self):
        self.assertIn('currentInline.remove()', self.text)
        self.assertIn('Ukryj szczegóły', self.text)
        self.assertIn('mi-inline-details-close', self.text)

    def test_details_button_passes_itself(self):
        self.assertIn('this.showDetails(b.dataset.market,b.dataset.ticker,b)', self.text)

    def test_no_scroll_to_bottom_panel(self):
        self.assertNotIn('scrollIntoView', self.text)
        self.assertNotIn('this.d.querySelector("#mi-details")', self.text)

if __name__ == "__main__":
    unittest.main()
