from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app.database.db import init_schema
from app.database.migrations import TARGET_SCHEMA_VERSION
import app.services.backup_retention as backup_retention
import app.services.migration_wizard as migration_wizard
import app.services.profile_manager as profile_manager


class ProfileEndToEndValidationTests(unittest.TestCase):
    """Symuluje migrację profilu pomiędzy dwoma komputerami."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self._environment(
            self.root / "computer_a"
        )
        self.target = self._environment(
            self.root / "computer_b"
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def _environment(root: Path) -> dict[str, Path]:
        data = root / "data"
        config = root / "config"
        state = root / "state"

        environment = {
            "root": root,
            "data": data,
            "config": config,
            "state": state,
            "db": data / "inwestor.db",
            "reports": data / "reports",
            "backup": data / "backup",
            "xtb": data / "xtb",
            "exports": data / "exports",
            "scanner": data / "scanner_universe.csv",
            "config_file": config / "config.json",
        }

        for key in (
            "data",
            "config",
            "state",
            "reports",
            "backup",
            "xtb",
            "exports",
        ):
            environment[key].mkdir(
                parents=True,
                exist_ok=True,
            )

        return environment

    @contextmanager
    def _patched_environment(
        self,
        environment: dict[str, Path],
    ):
        def retention(directory: Path):
            return backup_retention.apply_backup_retention(
                directory,
                config_path=environment["config_file"],
            )

        patchers = (
            patch.object(
                profile_manager,
                "USER_DATA_DIR",
                environment["data"],
            ),
            patch.object(
                profile_manager,
                "USER_CONFIG_DIR",
                environment["config"],
            ),
            patch.object(
                profile_manager,
                "USER_STATE_DIR",
                environment["state"],
            ),
            patch.object(
                profile_manager,
                "DB_PATH",
                environment["db"],
            ),
            patch.object(
                profile_manager,
                "REPORTS_DIR",
                environment["reports"],
            ),
            patch.object(
                profile_manager,
                "BACKUP_DIR",
                environment["backup"],
            ),
            patch.object(
                profile_manager,
                "XTB_DIR",
                environment["xtb"],
            ),
            patch.object(
                profile_manager,
                "EXPORTS_DIR",
                environment["exports"],
            ),
            patch.object(
                profile_manager,
                "USER_CONFIG_PATH",
                environment["config_file"],
            ),
            patch.object(
                profile_manager,
                "USER_SCANNER_PATH",
                environment["scanner"],
            ),
            patch.object(
                profile_manager,
                "ensure_user_directories",
                lambda: None,
            ),
            patch.object(
                profile_manager,
                "apply_backup_retention",
                retention,
            ),
        )

        for patcher in patchers:
            patcher.start()

        try:
            yield
        finally:
            for patcher in reversed(patchers):
                patcher.stop()

    @staticmethod
    def _create_database(
        path: Path,
        *,
        marker: str,
        schema_version: int = TARGET_SCHEMA_VERSION,
    ) -> None:
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        connection.execute(
            "PRAGMA foreign_keys = ON"
        )
        init_schema(connection)

        connection.execute(
            "DELETE FROM schema_migrations "
            "WHERE version > ?",
            (schema_version,),
        )

        if schema_version > TARGET_SCHEMA_VERSION:
            connection.execute(
                "INSERT OR REPLACE INTO schema_migrations("
                "version, applied_at, description"
                ") VALUES(?, '', 'future test schema')",
                (schema_version,),
            )

        connection.execute(
            "CREATE TABLE IF NOT EXISTS "
            "migration_e2e_marker(value TEXT)"
        )
        connection.execute(
            "DELETE FROM migration_e2e_marker"
        )
        connection.execute(
            "INSERT INTO migration_e2e_marker "
            "VALUES(?)",
            (marker,),
        )
        connection.commit()
        connection.close()

    @staticmethod
    def _marker(path: Path) -> str:
        connection = sqlite3.connect(path)
        try:
            row = connection.execute(
                "SELECT value "
                "FROM migration_e2e_marker"
            ).fetchone()
            return str(row[0])
        finally:
            connection.close()

    @staticmethod
    def _schema_version(path: Path) -> int:
        connection = sqlite3.connect(path)
        try:
            row = connection.execute(
                "SELECT COALESCE(MAX(version), 0) "
                "FROM schema_migrations"
            ).fetchone()
            return int(row[0] or 0)
        finally:
            connection.close()

    @staticmethod
    def _integrity(path: Path) -> str:
        connection = sqlite3.connect(path)
        try:
            return str(
                connection.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]
            )
        finally:
            connection.close()

    def _seed_source(
        self,
        *,
        schema_version: int = TARGET_SCHEMA_VERSION,
    ) -> None:
        self._create_database(
            self.source["db"],
            marker="COMPUTER_A",
            schema_version=schema_version,
        )
        self.source["config_file"].write_text(
            json.dumps(
                {
                    "profile": "computer-a",
                    "theme": "dark",
                }
            ),
            encoding="utf-8",
        )
        self.source["scanner"].write_text(
            "ticker,market\nPZU,GPW\n",
            encoding="utf-8",
        )
        (
            self.source["reports"]
            / "source-report.txt"
        ).write_text(
            "report-from-a",
            encoding="utf-8",
        )
        (
            self.source["xtb"]
            / "source-history.csv"
        ).write_text(
            "xtb-from-a",
            encoding="utf-8",
        )

    def _seed_target(self) -> None:
        self._create_database(
            self.target["db"],
            marker="COMPUTER_B",
        )
        self.target["config_file"].write_text(
            json.dumps(
                {
                    "profile": "computer-b",
                    "backup": {
                        "automatic_retention_limit": 20
                    },
                }
            ),
            encoding="utf-8",
        )
        self.target["scanner"].write_text(
            "ticker,market\nOLD,GPW\n",
            encoding="utf-8",
        )
        (
            self.target["reports"]
            / "target-report.txt"
        ).write_text(
            "report-from-b",
            encoding="utf-8",
        )
        (
            self.target["xtb"]
            / "target-history.csv"
        ).write_text(
            "xtb-from-b",
            encoding="utf-8",
        )

    def _export_source(self) -> Path:
        transfer = self.root / "transfer"
        transfer.mkdir(exist_ok=True)
        archive = transfer / "profile.inv"

        with self._patched_environment(
            self.source
        ):
            result = profile_manager.export_profile(
                archive,
                include_reports=True,
                include_backups=False,
                include_xtb=True,
                include_logs=False,
            )

        self.assertEqual(
            result["path"],
            str(archive),
        )
        self.assertTrue(archive.exists())
        return archive

    def test_current_profile_moves_between_computers(self):
        self._seed_source()
        self._seed_target()
        archive = self._export_source()

        with self._patched_environment(
            self.target
        ):
            wizard = migration_wizard.MigrationWizard(
                archive
            )
            state = wizard.run()

        self.assertTrue(state.completed)
        self.assertEqual(
            self._marker(self.target["db"]),
            "COMPUTER_A",
        )
        self.assertEqual(
            self._schema_version(
                self.target["db"]
            ),
            TARGET_SCHEMA_VERSION,
        )
        self.assertEqual(
            self._integrity(self.target["db"]),
            "ok",
        )

        config = json.loads(
            self.target["config_file"].read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(
            config["profile"],
            "computer-a",
        )
        self.assertEqual(
            self.target["scanner"].read_text(
                encoding="utf-8"
            ),
            "ticker,market\nPZU,GPW\n",
        )

        self.assertTrue(
            (
                self.target["reports"]
                / "source-report.txt"
            ).exists()
        )
        self.assertTrue(
            (
                self.target["reports"]
                / "target-report.txt"
            ).exists()
        )
        self.assertTrue(
            (
                self.target["xtb"]
                / "source-history.csv"
            ).exists()
        )
        self.assertTrue(
            (
                self.target["xtb"]
                / "target-history.csv"
            ).exists()
        )

        result = state.restore_result
        self.assertTrue(result["transactional"])
        self.assertFalse(
            result["migration"]["executed"]
        )
        self.assertEqual(
            result["migration"]["integrity_check"],
            "ok",
        )

    def test_older_profile_is_migrated_on_target(self):
        self._seed_source(
            schema_version=(
                TARGET_SCHEMA_VERSION - 1
            )
        )
        self._seed_target()
        archive = self._export_source()

        with self._patched_environment(
            self.target
        ):
            wizard = migration_wizard.MigrationWizard(
                archive
            )
            state = wizard.run()

        migration = state.restore_result[
            "migration"
        ]
        self.assertTrue(state.completed)
        self.assertTrue(migration["executed"])
        self.assertEqual(
            migration["schema_before"],
            TARGET_SCHEMA_VERSION - 1,
        )
        self.assertEqual(
            migration["schema_after"],
            TARGET_SCHEMA_VERSION,
        )
        self.assertEqual(
            self._marker(self.target["db"]),
            "COMPUTER_A",
        )
        self.assertEqual(
            self._integrity(self.target["db"]),
            "ok",
        )

    def test_preimport_backup_is_created(self):
        self._seed_source()
        self._seed_target()
        archive = self._export_source()

        with self._patched_environment(
            self.target
        ):
            state = (
                migration_wizard.MigrationWizard(
                    archive
                ).run()
            )

        backup_path = Path(
            state.restore_result[
                "preimport_backup"
            ]
        )
        self.assertTrue(backup_path.exists())
        self.assertEqual(
            backup_path.parent,
            self.target["backup"],
        )

        with self._patched_environment(
            self.target
        ):
            manifest = (
                profile_manager.inspect_profile(
                    backup_path
                )
            )

        self.assertEqual(
            manifest["format"],
            "inwestor-profile",
        )
        self.assertEqual(
            manifest[
                "database_schema_version"
            ],
            TARGET_SCHEMA_VERSION,
        )

    def test_newer_profile_is_rejected_without_changes(self):
        self._seed_source(
            schema_version=(
                TARGET_SCHEMA_VERSION + 1
            )
        )
        self._seed_target()
        archive = self._export_source()

        with self._patched_environment(
            self.target
        ):
            wizard = migration_wizard.MigrationWizard(
                archive
            )
            with self.assertRaisesRegex(
                ValueError,
                "nowszą wersję",
            ):
                wizard.run()

        self.assertTrue(wizard.state.failed)
        self.assertEqual(
            self._marker(self.target["db"]),
            "COMPUTER_B",
        )
        self.assertEqual(
            json.loads(
                self.target[
                    "config_file"
                ].read_text(
                    encoding="utf-8"
                )
            )["profile"],
            "computer-b",
        )

    def test_failed_swap_rolls_back_target(self):
        self._seed_source()
        self._seed_target()
        archive = self._export_source()

        original_swap = (
            profile_manager._swap_staged_path
        )
        calls = {"count": 0}

        def failing_swap(
            staged,
            destination,
            rollback,
        ):
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError(
                    "forced end-to-end failure"
                )
            return original_swap(
                staged,
                destination,
                rollback,
            )

        with self._patched_environment(
            self.target
        ):
            with patch.object(
                profile_manager,
                "_swap_staged_path",
                side_effect=failing_swap,
            ):
                wizard = (
                    migration_wizard.MigrationWizard(
                        archive
                    )
                )
                with self.assertRaisesRegex(
                    OSError,
                    "forced end-to-end failure",
                ):
                    wizard.run()

        self.assertTrue(wizard.state.failed)
        self.assertEqual(
            self._marker(self.target["db"]),
            "COMPUTER_B",
        )
        self.assertEqual(
            json.loads(
                self.target[
                    "config_file"
                ].read_text(
                    encoding="utf-8"
                )
            )["profile"],
            "computer-b",
        )
        self.assertFalse(
            (
                self.target["reports"]
                / "source-report.txt"
            ).exists()
        )
        self.assertFalse(
            (
                self.target["xtb"]
                / "source-history.csv"
            ).exists()
        )

    def test_wizard_event_sequence_is_complete(self):
        self._seed_source()
        self._seed_target()
        archive = self._export_source()

        with self._patched_environment(
            self.target
        ):
            state = (
                migration_wizard.MigrationWizard(
                    archive
                ).run()
            )

        steps = [
            event.step.value
            for event in state.events
        ]

        for expected in (
            "CREATED",
            "INSPECTING",
            "READY",
            "RESTORING",
            "VALIDATING",
            "COMPLETED",
        ):
            self.assertIn(expected, steps)

        self.assertLess(
            steps.index("INSPECTING"),
            steps.index("READY"),
        )
        self.assertLess(
            steps.index("READY"),
            steps.index("RESTORING"),
        )
        self.assertLess(
            steps.index("RESTORING"),
            steps.index("VALIDATING"),
        )
        self.assertLess(
            steps.index("VALIDATING"),
            steps.index("COMPLETED"),
        )


if __name__ == "__main__":
    unittest.main()
