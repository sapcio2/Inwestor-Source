import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_read_only(self):
  a=JS.index("function rankDailyActionItems(items)"); b=JS.index("function renderDecisionDailyActionSummary",a); x=JS[a:b]
  for f in ("fetch(","recordDecisionRecheck(","refreshMarketData","placeOrder(","executeOrder("): self.assertNotIn(f,x)
 def test_no_rewrite(self):
  a=JS.index("function rankDailyActionItems(items)"); b=JS.index("function renderDecisionDailyActionSummary",a); x=JS[a:b]
  self.assertNotIn("priority_action =",x); self.assertNotIn("decision =",x)
 def test_previous_contract(self):
  for t in ("decisionDailyActionSummary","renderDecisionDailyActionSummary","BRAK PILNEJ AKCJI","OBSERWUJ","WYMAGA UWAGI"): self.assertIn(t,JS)
if __name__=="__main__": unittest.main()
