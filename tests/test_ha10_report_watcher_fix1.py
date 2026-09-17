from datetime import datetime
import unittest
from unittest.mock import MagicMock, patch

from app.backend.scheduled_automation import ScheduledAutomation, scheduled_actions, WARSAW


class HA10ReportWatcherFIX1Tests(unittest.TestCase):
    def actions(self, value):
        return scheduled_actions(datetime.fromisoformat(value).replace(tzinfo=WARSAW))

    def test_report_watch_is_scheduled_every_15_minutes_also_outside_market_hours(self):
        at_0815 = self.actions("2026-09-17T08:15:00")
        self.assertTrue(any(a.kind == "REPORTS" and a.slot == "REPORTS:2026-09-17T08:15" for a in at_0815))
        at_0820 = self.actions("2026-09-17T08:20:00")
        self.assertFalse(any(a.kind == "REPORTS" for a in at_0820))
        weekend = self.actions("2026-09-19T10:30:00")
        self.assertTrue(any(a.kind == "REPORTS" for a in weekend))

    def test_report_watch_uses_fresh_connection_and_existing_detector(self):
        scheduler = ScheduledAutomation()
        connection = MagicMock()
        with patch("app.backend.scheduled_automation.connect", return_value=connection), \
             patch("app.services.gpw_report_publication.detect_gpw_report_publications", return_value={"status":"success"}) as detect:
            result = scheduler._run_report_watch()
        self.assertEqual(result["status"], "success")
        detect.assert_called_once_with(connection)
        connection.close.assert_called_once_with()

    def test_report_watch_skips_while_full_update_runs(self):
        scheduler = ScheduledAutomation()
        with patch("app.backend.scheduled_automation.automation_full_update_running", return_value=True), \
             patch("app.backend.scheduled_automation.connect") as connect_mock:
            with self.assertRaises(RuntimeError):
                scheduler._run_report_watch()
        connect_mock.assert_not_called()

    def test_startup_watch_retries_when_full_update_temporarily_owns_lock(self):
        scheduler = ScheduledAutomation()
        with patch.object(scheduler, "_run_report_watch", side_effect=[RuntimeError("busy"), {"status":"success"}]) as run:
            scheduler._run_startup_report_watch()
            self.assertTrue(scheduler._startup_report_watch_pending)
            scheduler._run_startup_report_watch()
            self.assertFalse(scheduler._startup_report_watch_pending)
        self.assertEqual(run.call_count, 2)

    def test_startup_provider_failure_does_not_stay_in_tight_retry_loop(self):
        scheduler = ScheduledAutomation()
        with patch.object(scheduler, "_run_report_watch", side_effect=OSError("network")), \
             patch("app.backend.scheduled_automation.log_exception") as log:
            scheduler._run_startup_report_watch()
        self.assertFalse(scheduler._startup_report_watch_pending)
        log.assert_called_once()


if __name__ == "__main__":
    unittest.main()
