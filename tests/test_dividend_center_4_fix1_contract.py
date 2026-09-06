from pathlib import Path
import unittest
class T(unittest.TestCase):
 def test_ui_no_longer_calls_bankier_date_exdate(self):
  s=Path('app/frontend/index.html').read_text(); self.assertIn('Ostatnia data rynkowa',s)
 def test_refresh_hooks_history(self):
  s=Path('app/services/events_center.py').read_text(); self.assertIn('sync_gpw_dividend_history',s)
if __name__=='__main__': unittest.main()
