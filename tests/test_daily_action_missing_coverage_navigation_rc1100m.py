import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
DETAILS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_symbols_become_buttons(self):
  self.assertIn("data-open-missing-coverage-instrument",DETAILS)
  self.assertIn('data-symbol="${item.symbol}"',DETAILS)
 def test_reuses_existing_navigation(self):
  self.assertIn("openDailyActionInstrument(missingCoverageButton.dataset.symbol, missingCoverageButton);",APP)
 def test_click_delegation(self):
  self.assertIn("[data-open-missing-coverage-instrument]",APP)
 def test_styles(self):
  self.assertIn(".daily-action-missing-coverage__instrument {",CSS)
if __name__=="__main__": unittest.main()
