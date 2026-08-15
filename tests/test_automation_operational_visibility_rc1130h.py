from datetime import datetime
from pathlib import Path
import unittest
from zoneinfo import ZoneInfo
from app.backend.automation import _automation_operational_schedule

WARSAW=ZoneInfo("Europe/Warsaw")
ROOT=Path(__file__).resolve().parents[1]

class AutomationOperationalVisibilityRC1130hTests(unittest.TestCase):
    def schedule(self,value):
        return _automation_operational_schedule(datetime.fromisoformat(value).replace(tzinfo=WARSAW))

    def test_saturday_points_quotes_to_monday(self):
        d=self.schedule("2026-08-15T11:45:00")
        self.assertEqual(d["next_gpw_quotes"],"2026-08-17T09:00+02:00")
        self.assertEqual(d["next_usa_quotes"],"2026-08-17T15:30+02:00")

    def test_saturday_next_full_is_sunday(self):
        self.assertEqual(self.schedule("2026-08-15T11:45:00")["next_full_update"],"2026-08-16T03:00+02:00")

    def test_weekday_next_quarter(self):
        d=self.schedule("2026-08-14T11:39:00")
        self.assertEqual(d["next_gpw_quotes"],"2026-08-14T11:45+02:00")
        self.assertEqual(d["next_usa_quotes"],"2026-08-14T15:30+02:00")

    def test_after_friday_market_moves_to_monday(self):
        d=self.schedule("2026-08-14T22:01:00")
        self.assertEqual(d["next_gpw_quotes"],"2026-08-17T09:00+02:00")
        self.assertEqual(d["next_usa_quotes"],"2026-08-17T15:30+02:00")

    def test_scheduler_active(self):
        d=self.schedule("2026-08-15T11:45:00")
        self.assertTrue(d["scheduler_active"])
        self.assertEqual(d["timezone"],"Europe/Warsaw")

    def test_frontend_contract(self):
        s=(ROOT/"app/frontend/automation.js").read_text()
        for x in ("operational_schedule","Następny FULL","Następne GPW","Następne USA"):
            self.assertIn(x,s)

if __name__=="__main__": unittest.main()
