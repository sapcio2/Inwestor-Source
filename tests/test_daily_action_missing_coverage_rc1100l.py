import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_helpers(self):
  self.assertIn("function dailyActionMissingCoverageDiagnostics(items)",JS)
  self.assertIn("function renderDailyActionMissingCoverageDiagnostics(items)",JS)
 def test_filters_none_partial(self):
  self.assertIn('item?.coverage?.level === "NONE"',JS)
  self.assertIn('item?.coverage?.level === "PARTIAL"',JS)
 def test_user_labels(self):
  for x in ("Braki danych","Brak historii:","Częściowa historia:"): self.assertIn(x,JS)
 def test_rendered(self):
  self.assertIn("${renderDailyActionMissingCoverageDiagnostics(items)}",JS)
 def test_symbols(self):
  self.assertIn('rows.map((item) => item.symbol).join(", ")',JS)
 def test_styles(self):
  self.assertIn(".daily-action-missing-coverage {",CSS)
if __name__=="__main__": unittest.main()
