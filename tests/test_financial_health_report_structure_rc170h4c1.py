from pathlib import Path
import unittest


class FinancialHealthReportStructureRC170h4c1Tests(unittest.TestCase):
    def test_backend_only_foundation(self):
        m=Path("app/backend/financial_health_report.py").read_text()
        for token in ("piotroski_f_score","altman_z_score","beneish_m_score","financial_health_context"):
            self.assertIn(token,m)
        self.assertNotIn("dcf_",m.lower())
        self.assertNotIn("comparable_",m.lower())
        self.assertNotIn("FastAPI",m)
        self.assertNotIn("@router",m)
        self.assertNotIn("health_score",m)


if __name__=="__main__":
    unittest.main()
