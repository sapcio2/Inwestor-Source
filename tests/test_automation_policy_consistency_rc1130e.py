from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class AutomationPolicyConsistencyRC1130eTests(unittest.TestCase):
    def test_backend_exposes_canonical_schedule_policy(self):
        source = (ROOT / 'app/backend/automation.py').read_text()
        self.assertIn('"startup_update": "SCHEDULED_03_00"', source)
        self.assertIn('"full_update_schedule": "03:00 Europe/Warsaw"', source)
        self.assertIn('"quotes_schedule": "GPW 09:00–17:10 / USA 15:30–22:00 / co 15 min / pn–pt"', source)
        self.assertIn('"xtb_import": "MANUAL_WEB"', source)
        self.assertIn('"full_update_includes_xtb": False', source)

    def test_frontend_describes_scheduled_full_update(self):
        source = (ROOT / 'app/frontend/automation.js').read_text()
        self.assertIn('policy.startup_update === "SCHEDULED_03_00"', source)
        self.assertIn('Codziennie o 03:00', source)
        self.assertNotIn('policy.startup_update === "AUTO_BACKEND_START"', source)

    def test_frontend_explains_quotes_xtb_and_stale_runs(self):
        source = (ROOT / 'app/frontend/automation.js').read_text()
        self.assertIn('Notowania automatyczne', source)
        self.assertIn('policy.quotes_schedule', source)
        self.assertIn('Ręczny import WWW (poza full-update)', source)
        self.assertIn('Historyczne RUNNING', source)
        self.assertIn('nie oznacza aktywnego zadania', source)

if __name__ == '__main__':
    unittest.main()
