
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_button(self):
        self.assertIn("data-open-daily-action-instrument", DETAILS)
        self.assertIn('data-symbol="${item.symbol}"', DETAILS)
        self.assertIn("Otwórz", DETAILS)

    def test_helper(self):
        self.assertIn("function openDailyActionInstrument(symbol, sourceElement = null)", APP)

    def test_custom_event(self):
        self.assertIn('new CustomEvent("inwestor:open-instrument"', APP)
        self.assertIn('source: "daily-action-ranking"', APP)

    def test_fallback_selectors(self):
        for token in ("[data-symbol=", "[data-ticker=", "[data-instrument="):
            self.assertIn(token, APP)

    def test_click_delegation(self):
        self.assertIn("[data-open-daily-action-instrument]", APP)
        self.assertIn("openDailyActionInstrument(instrumentButton.dataset.symbol, instrumentButton);", APP)

    def test_styles(self):
        self.assertIn(".daily-action-ranking__open {", CSS)
        self.assertIn(".daily-action-open-focus {", CSS)

if __name__ == "__main__":
    unittest.main()
