import unittest
from pathlib import Path
class T(unittest.TestCase):
 def test_contract(self):
  r=Path("app/backend/routes/home_assistant.py").read_text(); m=Path("app/database/migrations.py").read_text(); a=Path("app/api/internal.py").read_text(); self.assertIn("/system-alert-events",r); self.assertIn('description="Zwraca trwały, zdeduplikowany feed',r); self.assertIn("_ensure_system_alert_event_tables(connection)",m); self.assertIn("def system_alert_events_after_id(",a)
