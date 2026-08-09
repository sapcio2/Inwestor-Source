import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
 def test_helpers(self):
  self.assertIn("function dailyActionRankingTrustGuard(items)",JS)
  self.assertIn("function renderDailyActionRankingTrustGuard(items)",JS)
 def test_reuses_trust(self):
  self.assertIn("dailyActionCoverageSummary(items)",JS)
  self.assertIn("dailyActionCoverageTrustLevel(summary)",JS)
 def test_states(self):
  for x in ("OSTROŻNIE","UMIARKOWANE ZAUFANIE","DOBRE POKRYCIE"): self.assertIn(x,JS)
 def test_low_message(self):
  self.assertIn("Kolejność rankingu traktuj orientacyjnie.",JS)
 def test_render(self):
  self.assertIn("${renderDailyActionRankingTrustGuard(items)}",JS)
 def test_styles(self):
  self.assertIn(".daily-action-ranking-guard {",CSS)
if __name__=="__main__": unittest.main()
