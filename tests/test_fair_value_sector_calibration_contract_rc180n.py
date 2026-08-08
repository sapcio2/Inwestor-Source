from pathlib import Path
import unittest
class Contract(unittest.TestCase):
 def test_contract(self):
  s=Path('app/backend/schemas.py').read_text(); j=Path('app/frontend/fair_value.js').read_text(); self.assertIn('confidence_label',s); self.assertIn('fair_value_low',s); self.assertIn('Zakres ${money(x.fair_value_low',j)
 def test_no_auto_trade(self):
  t=Path('app/backend/fair_value.py').read_text()+Path('app/backend/comparable_valuation.py').read_text(); self.assertNotIn('submit_order(',t); self.assertNotIn('execute_order(',t)
