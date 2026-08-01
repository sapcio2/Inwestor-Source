from pathlib import Path
import unittest
from unittest.mock import Mock

from app.services.migration_wizard import (
    WizardEvent,
    WizardState,
    WizardStatus,
    WizardStep,
)
from app.ui.dialogs.migration_progress_dialog import MigrationProgressDialog


class MigrationProgressDialogTests(unittest.TestCase):
    def test_capture_event_only_enqueues_event(self):
        dialog = object.__new__(MigrationProgressDialog)
        dialog._events = Mock()
        event = WizardEvent(
            step=WizardStep.RESTORING,
            status=WizardStatus.RUNNING,
            message="Restore",
            created_at="2026-08-01T16:00:00",
        )
        state = WizardState(source=Path("/tmp/profile.inv"))

        MigrationProgressDialog._capture_event(dialog, event, state)

        dialog._events.put.assert_called_once_with(event)

    def test_render_event_updates_widgets(self):
        dialog = object.__new__(MigrationProgressDialog)
        dialog.step_var = Mock()
        dialog.status_var = Mock()
        dialog.events_list = Mock()
        event = WizardEvent(
            step=WizardStep.VALIDATING,
            status=WizardStatus.RUNNING,
            message="Walidacja",
            created_at="2026-08-01T16:00:00",
        )

        MigrationProgressDialog._render_event(dialog, event)

        dialog.step_var.set.assert_called_once_with("VALIDATING")
        dialog.status_var.set.assert_called_once_with("Walidacja")
        dialog.events_list.insert.assert_called_once()
        dialog.events_list.see.assert_called_once_with("end")

    def test_success_sets_result_and_finishes(self):
        dialog = object.__new__(MigrationProgressDialog)
        dialog.result = None
        dialog._finish = Mock()
        state = WizardState(
            source=Path("/tmp/profile.inv"),
            step=WizardStep.COMPLETED,
        )

        MigrationProgressDialog._restore_success(dialog, state)

        self.assertIs(dialog.result, state)
        dialog._finish.assert_called_once()

    def test_error_is_saved_and_finishes(self):
        dialog = object.__new__(MigrationProgressDialog)
        dialog.error = None
        dialog._finish = Mock()
        error = RuntimeError("forced error")

        MigrationProgressDialog._restore_error(dialog, error)

        self.assertIs(dialog.error, error)
        dialog._finish.assert_called_once()

    def test_close_is_ignored_while_running(self):
        dialog = object.__new__(MigrationProgressDialog)
        dialog._finished = False
        dialog._cleanup = Mock()
        dialog.destroy = Mock()

        MigrationProgressDialog._close_requested(dialog)

        dialog._cleanup.assert_not_called()
        dialog.destroy.assert_not_called()

    def test_close_destroys_after_finish(self):
        dialog = object.__new__(MigrationProgressDialog)
        dialog._finished = True
        dialog._cleanup = Mock()
        dialog.destroy = Mock()

        MigrationProgressDialog._close_requested(dialog)

        dialog._cleanup.assert_called_once()
        dialog.destroy.assert_called_once()

    def test_show_raises_worker_error(self):
        dialog = object.__new__(MigrationProgressDialog)
        dialog.result = None
        dialog.error = RuntimeError("restore failed")
        dialog.grab_set = Mock()
        dialog.wait_window = Mock()

        with self.assertRaisesRegex(RuntimeError, "restore failed"):
            MigrationProgressDialog.show(dialog)


if __name__ == "__main__":
    unittest.main()
