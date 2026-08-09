import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
DETAILS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_navigation_reuses_ui_only_helper(self):
  self.assertIn("function openDailyActionInstrument",APP)
  a=APP.index("function openDailyActionInstrument")
  b=APP.index("document.addEventListener",a)
  block=APP[a:b]
  for f in ("fetch(","recordDecisionRecheck(","refreshMarketData","placeOrder(","executeOrder("): self.assertNotIn(f,block)
 def test_missing_coverage_layer_remains_read_only(self):
  a=DETAILS.index("function dailyActionMissingCoverageDiagnostics(items)")
  b=DETAILS.index("function renderDailyActionRankingTrustGuard(items)",a)
  block=DETAILS[a:b]
  self.assertNotIn("priority_action =",block)
  self.assertNotIn("decision =",block)
 def test_previous_contract(self):
  for x in ("Braki danych","Brak historii:","Częściowa historia:"): self.assertIn(x,DETAILS)
if __name__=="__main__": unittest.main()
