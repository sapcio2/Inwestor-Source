from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class ReportCenterRC11bTests(unittest.TestCase):
 def test_backend_contract(self):
  s=(ROOT/"app/services/report_center.py").read_text(); self.assertIn("_financial_statement_summary",s); self.assertIn("results_available_count",s); self.assertIn("has_financial_statement",s)
 def test_frontend_contract(self):
  s=(ROOT/"app/frontend/report_center.js").read_text();
  for x in ("renderFinancialStatement(statement)","Wyniki finansowe w bazie","Przychody","EBITDA","Zysk netto","FCF"): self.assertIn(x,s)
 def test_no_predictions(self):
  s=(ROOT/"app/frontend/report_center.js").read_text(); self.assertNotIn("Przewidywany termin",s); self.assertNotIn("Szacowany termin",s)
if __name__=="__main__": unittest.main()
