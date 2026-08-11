import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_read_only(self):
  a=JS.index("function dailyActionRankingTrustGuard(items)")
  b=JS.index('function renderDailyActionRanking(items, limit = 5, activeSymbol = "")',a)
  block=JS[a:b]
  for f in ("fetch(","recordDecisionRecheck(","refreshMarketData","refreshFundamental","placeOrder(","executeOrder("): self.assertNotIn(f,block)
 def test_no_sort_or_score_change(self):
  a=JS.index("function dailyActionRankingTrustGuard(items)")
  b=JS.index('function renderDailyActionRanking(items, limit = 5, activeSymbol = "")',a)
  block=JS[a:b]
  self.assertNotIn(".sort(",block)
  self.assertNotIn("priority_action =",block)
  self.assertNotIn("decision =",block)
 def test_previous_contract(self):
  for x in ("dailyActionCoverageTrustLevel","data-coverage-trust","WYSOKIE","ŚREDNIE","NISKIE"): self.assertIn(x,JS)
if __name__=="__main__": unittest.main()
