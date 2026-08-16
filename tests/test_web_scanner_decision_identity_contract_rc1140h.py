from pathlib import Path
import unittest
R=Path(__file__).resolve().parents[1]
class T(unittest.TestCase):
 def test_scanner_identity(self):
  t=(R/'app/backend/routes/scanner.py').read_text(); self.assertIn('CurrentIdentity',t); self.assertGreaterEqual(t.count('user_id=int(identity.user["id"])'),3)
 def test_decision_identity(self):
  t=(R/'app/backend/routes/decision_center.py').read_text(); self.assertIn('api.composite_rating_decision_details(',t); self.assertIn('api.composite_rating_decision_history(',t); self.assertIn('api.composite_rating_decision_recheck_record(',t)
 def test_shared_scanner_cache(self):
  t=(R/'app/database/db.py').read_text(); s=t.index('CREATE TABLE IF NOT EXISTS scanner_results'); self.assertNotIn('user_id',t[s:s+1800])
