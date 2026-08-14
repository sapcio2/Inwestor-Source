from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

from app.backend import startup_automation


class StartupAutomationRC1130cTests(unittest.TestCase):
    def test_startup_full_update_uses_fresh_connection_and_closes_it(self):
        connection = Mock()
        expected = {"run_id": 36, "status": "SUCCESS"}

        with patch.object(startup_automation, "connect", return_value=connection) as connect, \
             patch.object(
                 startup_automation,
                 "automation_run_full_update",
                 return_value=expected,
             ) as full_update:
            result = startup_automation.run_startup_full_update()

        self.assertEqual(result, expected)
        connect.assert_called_once_with()
        full_update.assert_called_once_with(connection)
        connection.close.assert_called_once_with()

    def test_startup_thread_is_daemon_and_non_blocking(self):
        with patch.object(startup_automation, "_startup_worker") as worker:
            thread = startup_automation.start_startup_full_update()
            thread.join(timeout=1)

        self.assertTrue(thread.daemon)
        self.assertEqual(thread.name, "inwestor-startup-full-update")
        worker.assert_called_once_with()

    def test_expected_busy_race_is_swallowed(self):
        with patch.object(
            startup_automation,
            "run_startup_full_update",
            side_effect=RuntimeError("Pełna aktualizacja już trwa."),
        ), patch.object(startup_automation, "log_exception") as log_exception:
            startup_automation._startup_worker()

        log_exception.assert_not_called()


if __name__ == "__main__":
    unittest.main()
