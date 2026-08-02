from pathlib import Path
import unittest
from unittest.mock import Mock

from app.services.migration_wizard import WizardState, WizardStep
from app.ui.dialogs.migration_wizard_dialog import MigrationWizardDialog


class MigrationWizardDialogTests(unittest.TestCase):
    def test_accept_sets_true_for_compatible_state(self):
        dialog = object.__new__(MigrationWizardDialog)
        dialog.state = WizardState(
            source=Path("/tmp/profile.inv"),
            step=WizardStep.READY,
            compatible=True,
        )
        dialog.result = False
        dialog.destroy = Mock()
        MigrationWizardDialog._accept(dialog)
        self.assertTrue(dialog.result)
        dialog.destroy.assert_called_once()

    def test_accept_ignores_missing_state(self):
        dialog = object.__new__(MigrationWizardDialog)
        dialog.state = None
        dialog.result = False
        dialog.destroy = Mock()
        MigrationWizardDialog._accept(dialog)
        self.assertFalse(dialog.result)
        dialog.destroy.assert_not_called()

    def test_cancel_sets_false_and_destroys(self):
        dialog = object.__new__(MigrationWizardDialog)
        dialog.result = True
        dialog.destroy = Mock()
        MigrationWizardDialog._cancel(dialog)
        self.assertFalse(dialog.result)
        dialog.destroy.assert_called_once()

    def test_fill_steps_lists_migration_path(self):
        dialog = object.__new__(MigrationWizardDialog)
        dialog.steps_list = Mock()
        MigrationWizardDialog._fill_steps(
            dialog,
            (
                {"from": 404, "to": 405},
                {"from": 405, "to": 407},
            ),
        )
        calls = dialog.steps_list.insert.call_args_list
        self.assertEqual(len(calls), 2)
        self.assertIn("404 → 405", calls[0].args[1])
        self.assertIn("405 → 407", calls[1].args[1])

    def test_fill_steps_shows_no_migration_message(self):
        dialog = object.__new__(MigrationWizardDialog)
        dialog.steps_list = Mock()
        MigrationWizardDialog._fill_steps(dialog, ())
        dialog.steps_list.insert.assert_called_once()
        self.assertIn(
            "nie jest potrzebna",
            dialog.steps_list.insert.call_args.args[1],
        )

    def test_show_is_modal_and_returns_result(self):
        dialog = object.__new__(MigrationWizardDialog)
        dialog.result = True
        dialog.grab_set = Mock()
        dialog.wait_window = Mock()
        result = MigrationWizardDialog.show(dialog)
        self.assertTrue(result)
        dialog.grab_set.assert_called_once()
        dialog.wait_window.assert_called_once()


if __name__ == "__main__":
    unittest.main()
