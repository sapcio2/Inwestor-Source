import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_helpers(self):
  self.assertIn("function rankDailyActionItems(items)",JS); self.assertIn('function renderDailyActionRanking(items, limit = 5, activeSymbol = "")',JS)
 def test_reuses_daily_action(self):
  a=JS.index("function rankDailyActionItems(items)"); b=JS.index("function renderDailyActionRanking",a)
  self.assertIn("decisionDailyActionSummary(history)",JS[a:b])
 def test_sort(self):
  self.assertIn("b.priority - a.priority",JS); self.assertIn("a.symbol.localeCompare(b.symbol)",JS)
 def test_top5_empty(self):
  self.assertIn("limit = 5",JS); self.assertIn("Brak pozycji do oceny",JS); self.assertIn("Priorytety dnia",JS)
 def test_markup(self):
  self.assertIn('data-daily-action-rank="${index + 1}"',JS); self.assertIn('data-daily-action-level="${item.level}"',JS)
 def test_styles(self):
  self.assertIn(".daily-action-ranking {",CSS)
if __name__=="__main__": unittest.main()
