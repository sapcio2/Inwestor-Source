from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_contract(self):
        s=Path('app/backend/decision_center.py').read_text(encoding='utf-8')
        self.assertIn('def _hard_financial_risk_guard(',s)
        self.assertIn('def _apply_hard_financial_risk_guard(',s)
        self.assertIn('NIE DOKUPUJ — WYMAGANA ANALIZA RYZYKA FINANSOWEGO',s)
