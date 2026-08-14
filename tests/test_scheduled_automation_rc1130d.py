from __future__ import annotations

from datetime import datetime
import unittest
from zoneinfo import ZoneInfo

from app.backend.scheduled_automation import scheduled_actions

WARSAW = ZoneInfo("Europe/Warsaw")


class ScheduledAutomationRC1130dTests(unittest.TestCase):
    def kinds(self, value: str):
        actions = scheduled_actions(datetime.fromisoformat(value).replace(tzinfo=WARSAW))
        return [(item.kind, item.scope) for item in actions]

    def test_daily_full_update_at_0300(self):
        self.assertIn(("FULL", ""), self.kinds("2026-08-15T03:00:00"))
        self.assertNotIn(("FULL", ""), self.kinds("2026-08-15T03:01:00"))

    def test_gpw_every_quarter_hour_on_weekday(self):
        self.assertIn(("QUOTES", "GPW"), self.kinds("2026-08-14T09:00:00"))
        self.assertIn(("QUOTES", "GPW"), self.kinds("2026-08-14T17:00:00"))
        self.assertNotIn(("QUOTES", "GPW"), self.kinds("2026-08-14T17:15:00"))

    def test_usa_every_quarter_hour_on_weekday(self):
        self.assertIn(("QUOTES", "USA"), self.kinds("2026-08-14T15:30:00"))
        self.assertIn(("QUOTES", "USA"), self.kinds("2026-08-14T22:00:00"))
        self.assertNotIn(("QUOTES", "USA"), self.kinds("2026-08-14T22:15:00"))

    def test_quotes_do_not_run_on_weekend(self):
        self.assertEqual([], [x for x in self.kinds("2026-08-15T16:00:00") if x[0] == "QUOTES"])

    def test_overlap_runs_both_markets(self):
        values = self.kinds("2026-08-14T16:00:00")
        self.assertIn(("QUOTES", "GPW"), values)
        self.assertIn(("QUOTES", "USA"), values)


if __name__ == "__main__":
    unittest.main()
