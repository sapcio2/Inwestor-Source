from __future__ import annotations

from pathlib import Path
import unittest
from unittest.mock import patch

from app.services.migration_wizard import (
    MigrationWizard,
    WizardStatus,
    WizardStep,
)


class MigrationWizardTests(unittest.TestCase):
    def setUp(self):
        self.source = Path("/tmp/profile.inv")

    @staticmethod
    def _manifest(schema: int = 406):
        return {
            "format": "inwestor-profile",
            "format_version": 1,
            "database_schema_version": schema,
            "files": [],
            "file_count": 0,
        }

    @staticmethod
    def _analysis(
        *,
        compatible=True,
        migration_required=False,
        source=406,
        target=406,
        reason="Profil aktualny.",
    ):
        return {
            "compatible": compatible,
            "migration_required": (
                migration_required
            ),
            "direction": (
                "upgrade"
                if migration_required
                else "current"
            ),
            "source_schema_version": source,
            "target_schema_version": target,
            "steps": [],
            "reason": reason,
        }

    @staticmethod
    def _result(
        *,
        executed=False,
        schema_before=406,
        schema_after=406,
    ):
        return {
            "source": "/tmp/profile.inv",
            "manifest": {},
            "imported": [
                "database",
                "config",
            ],
            "preimport_backup": "/tmp/before.inv",
            "transactional": True,
            "migration": {
                "compatible": True,
                "migration_required": (
                    executed
                ),
                "direction": (
                    "upgrade"
                    if executed
                    else "current"
                ),
                "source_schema_version": (
                    schema_before
                ),
                "target_schema_version": 406,
                "steps": [],
                "reason": "",
                "schema_before": schema_before,
                "schema_after": schema_after,
                "integrity_check": "ok",
                "foreign_key_check": "ok",
                "executed": executed,
            },
        }

    def test_initial_state_is_created(self):
        wizard = MigrationWizard(self.source)

        self.assertEqual(
            wizard.state.step,
            WizardStep.CREATED,
        )
        self.assertEqual(
            wizard.state.events[0].status,
            WizardStatus.PENDING,
        )

    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_inspect_sets_ready_state(
        self,
        inspect_mock,
        analyze_mock,
    ):
        inspect_mock.return_value = self._manifest()
        analyze_mock.return_value = self._analysis()

        wizard = MigrationWizard(self.source)
        state = wizard.inspect()

        self.assertEqual(
            state.step,
            WizardStep.READY,
        )
        self.assertTrue(state.compatible)
        self.assertFalse(
            state.migration_required
        )

    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_inspect_reports_required_migration(
        self,
        inspect_mock,
        analyze_mock,
    ):
        inspect_mock.return_value = self._manifest(
            405
        )
        analyze_mock.return_value = self._analysis(
            migration_required=True,
            source=405,
            target=406,
        )

        wizard = MigrationWizard(self.source)
        state = wizard.inspect()

        self.assertTrue(
            state.migration_required
        )
        self.assertEqual(
            state.source_schema_version,
            405,
        )
        self.assertEqual(
            state.target_schema_version,
            406,
        )

    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_incompatible_profile_sets_failed_state(
        self,
        inspect_mock,
        analyze_mock,
    ):
        inspect_mock.return_value = self._manifest(
            999
        )
        analyze_mock.return_value = self._analysis(
            compatible=False,
            source=999,
            target=406,
            reason="Profil z nowszej wersji.",
        )

        wizard = MigrationWizard(self.source)

        with self.assertRaisesRegex(
            ValueError,
            "nowszej wersji",
        ):
            wizard.inspect()

        self.assertTrue(wizard.state.failed)
        self.assertIn(
            "nowszej wersji",
            wizard.state.error,
        )

    @patch(
        "app.services.migration_wizard."
        "import_profile"
    )
    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_run_executes_full_process(
        self,
        inspect_mock,
        analyze_mock,
        import_mock,
    ):
        inspect_mock.return_value = self._manifest()
        analyze_mock.return_value = self._analysis()
        import_mock.return_value = self._result()

        wizard = MigrationWizard(self.source)
        state = wizard.run()

        self.assertTrue(state.completed)
        self.assertEqual(
            state.step,
            WizardStep.COMPLETED,
        )
        self.assertEqual(
            state.restore_result["imported"],
            ["database", "config"],
        )
        import_mock.assert_called_once()

    @patch(
        "app.services.migration_wizard."
        "import_profile"
    )
    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_run_passes_restore_options(
        self,
        inspect_mock,
        analyze_mock,
        import_mock,
    ):
        inspect_mock.return_value = self._manifest()
        analyze_mock.return_value = self._analysis()
        import_mock.return_value = self._result()

        wizard = MigrationWizard(
            self.source,
            replace_database=False,
            import_reports=False,
            import_backups=True,
            import_xtb=False,
            create_preimport_backup=False,
        )
        wizard.run()

        import_mock.assert_called_once_with(
            self.source,
            replace_database=False,
            import_reports=False,
            import_backups=True,
            import_xtb=False,
            create_preimport_backup=False,
        )

    @patch(
        "app.services.migration_wizard."
        "import_profile"
    )
    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_restore_failure_sets_failed_state(
        self,
        inspect_mock,
        analyze_mock,
        import_mock,
    ):
        inspect_mock.return_value = self._manifest()
        analyze_mock.return_value = self._analysis()
        import_mock.side_effect = RuntimeError(
            "forced restore failure"
        )

        wizard = MigrationWizard(self.source)

        with self.assertRaisesRegex(
            RuntimeError,
            "forced restore failure",
        ):
            wizard.run()

        self.assertTrue(wizard.state.failed)
        self.assertIn(
            "forced restore failure",
            wizard.state.error,
        )

    @patch(
        "app.services.migration_wizard."
        "import_profile"
    )
    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_invalid_restore_report_is_rejected(
        self,
        inspect_mock,
        analyze_mock,
        import_mock,
    ):
        inspect_mock.return_value = self._manifest()
        analyze_mock.return_value = self._analysis()
        result = self._result()
        result["transactional"] = False
        import_mock.return_value = result

        wizard = MigrationWizard(self.source)

        with self.assertRaisesRegex(
            ValueError,
            "transakcyjnie",
        ):
            wizard.run()

        self.assertTrue(wizard.state.failed)

    @patch(
        "app.services.migration_wizard."
        "import_profile"
    )
    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_progress_callback_receives_events(
        self,
        inspect_mock,
        analyze_mock,
        import_mock,
    ):
        inspect_mock.return_value = self._manifest()
        analyze_mock.return_value = self._analysis()
        import_mock.return_value = self._result()
        events = []

        wizard = MigrationWizard(
            self.source,
            progress_callback=lambda event, state: (
                events.append(
                    (
                        event.step,
                        event.status,
                        state.step,
                    )
                )
            ),
        )
        wizard.run()

        self.assertIn(
            (
                WizardStep.COMPLETED,
                WizardStatus.SUCCESS,
                WizardStep.COMPLETED,
            ),
            events,
        )
        self.assertGreaterEqual(
            len(events),
            5,
        )

    @patch(
        "app.services.migration_wizard."
        "import_profile"
    )
    @patch(
        "app.services.migration_wizard."
        "analyze_profile_migration"
    )
    @patch(
        "app.services.migration_wizard."
        "inspect_profile"
    )
    def test_completed_run_is_idempotent(
        self,
        inspect_mock,
        analyze_mock,
        import_mock,
    ):
        inspect_mock.return_value = self._manifest()
        analyze_mock.return_value = self._analysis()
        import_mock.return_value = self._result()

        wizard = MigrationWizard(self.source)
        first = wizard.run()
        second = wizard.run()

        self.assertIs(first, second)
        import_mock.assert_called_once()

    def test_state_can_be_serialized(self):
        wizard = MigrationWizard(self.source)
        data = wizard.state.to_dict()

        self.assertEqual(
            data["source"],
            str(self.source),
        )
        self.assertEqual(
            data["step"],
            "CREATED",
        )
        self.assertEqual(
            data["events"][0]["status"],
            "PENDING",
        )


if __name__ == "__main__":
    unittest.main()
