from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from app.services.profile_manager import (
    analyze_profile_migration,
    import_profile,
    inspect_profile,
)


class WizardStep(str, Enum):
    CREATED = "CREATED"
    INSPECTING = "INSPECTING"
    READY = "READY"
    RESTORING = "RESTORING"
    VALIDATING = "VALIDATING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class WizardStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"


@dataclass(frozen=True, slots=True)
class WizardEvent:
    step: WizardStep
    status: WizardStatus
    message: str
    created_at: str

    def to_dict(self) -> dict[str, str]:
        return {
            "step": self.step.value,
            "status": self.status.value,
            "message": self.message,
            "created_at": self.created_at,
        }


@dataclass(slots=True)
class WizardState:
    source: Path
    step: WizardStep = WizardStep.CREATED
    compatible: bool | None = None
    migration_required: bool = False
    source_schema_version: int | None = None
    target_schema_version: int | None = None
    manifest: dict[str, Any] = field(
        default_factory=dict
    )
    migration_analysis: dict[str, Any] = field(
        default_factory=dict
    )
    restore_result: dict[str, Any] = field(
        default_factory=dict
    )
    error: str = ""
    events: list[WizardEvent] = field(
        default_factory=list
    )

    @property
    def completed(self) -> bool:
        return self.step == WizardStep.COMPLETED

    @property
    def failed(self) -> bool:
        return self.step == WizardStep.FAILED

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": str(self.source),
            "step": self.step.value,
            "compatible": self.compatible,
            "migration_required": (
                self.migration_required
            ),
            "source_schema_version": (
                self.source_schema_version
            ),
            "target_schema_version": (
                self.target_schema_version
            ),
            "manifest": dict(self.manifest),
            "migration_analysis": dict(
                self.migration_analysis
            ),
            "restore_result": dict(
                self.restore_result
            ),
            "error": self.error,
            "events": [
                event.to_dict()
                for event in self.events
            ],
        }


ProgressCallback = Callable[
    [WizardEvent, WizardState],
    None,
]


class MigrationWizard:
    """Orkiestruje inspekcję i bezpieczny restore profilu."""

    def __init__(
        self,
        source: Path,
        *,
        replace_database: bool = True,
        import_reports: bool = True,
        import_backups: bool = False,
        import_xtb: bool = True,
        create_preimport_backup: bool = True,
        progress_callback: ProgressCallback | None = None,
    ):
        self.state = WizardState(
            source=Path(source)
        )
        self.replace_database = bool(
            replace_database
        )
        self.import_reports = bool(
            import_reports
        )
        self.import_backups = bool(
            import_backups
        )
        self.import_xtb = bool(import_xtb)
        self.create_preimport_backup = bool(
            create_preimport_backup
        )
        self.progress_callback = progress_callback

        self._record(
            WizardStep.CREATED,
            WizardStatus.PENDING,
            "Kreator migracji został utworzony.",
        )

    @staticmethod
    def _timestamp() -> str:
        return datetime.now().isoformat(
            timespec="seconds"
        )

    def _record(
        self,
        step: WizardStep,
        status: WizardStatus,
        message: str,
    ) -> WizardEvent:
        self.state.step = step
        event = WizardEvent(
            step=step,
            status=status,
            message=str(message),
            created_at=self._timestamp(),
        )
        self.state.events.append(event)

        if self.progress_callback is not None:
            self.progress_callback(
                event,
                self.state,
            )

        return event

    def inspect(self) -> WizardState:
        self.state.error = ""
        self._record(
            WizardStep.INSPECTING,
            WizardStatus.RUNNING,
            "Sprawdzanie manifestu i zgodności backupu.",
        )

        try:
            manifest = inspect_profile(
                self.state.source
            )
            analysis = analyze_profile_migration(
                manifest
            )

            self.state.manifest = manifest
            self.state.migration_analysis = (
                analysis
            )
            self.state.compatible = bool(
                analysis.get("compatible")
            )
            self.state.migration_required = bool(
                analysis.get(
                    "migration_required"
                )
            )
            self.state.source_schema_version = (
                analysis.get(
                    "source_schema_version"
                )
            )
            self.state.target_schema_version = (
                analysis.get(
                    "target_schema_version"
                )
            )

            if not self.state.compatible:
                reason = str(
                    analysis.get("reason")
                    or "Backup jest niezgodny."
                )
                raise ValueError(reason)

            message = (
                "Backup jest zgodny i wymaga "
                "migracji schematu."
                if self.state.migration_required
                else "Backup jest zgodny i aktualny."
            )

            self._record(
                WizardStep.READY,
                WizardStatus.SUCCESS,
                message,
            )
            return self.state

        except Exception as exc:
            self._fail(
                "Inspekcja backupu nie powiodła się.",
                exc,
            )
            raise

    def execute(self) -> WizardState:
        if self.state.step in {
            WizardStep.CREATED,
            WizardStep.FAILED,
        }:
            self.inspect()

        if self.state.step != WizardStep.READY:
            raise RuntimeError(
                "Kreator nie jest gotowy "
                "do przywracania profilu."
            )

        self._record(
            WizardStep.RESTORING,
            WizardStatus.RUNNING,
            "Rozpoczęto transakcyjne "
            "przywracanie profilu.",
        )

        try:
            result = import_profile(
                self.state.source,
                replace_database=(
                    self.replace_database
                ),
                import_reports=(
                    self.import_reports
                ),
                import_backups=(
                    self.import_backups
                ),
                import_xtb=self.import_xtb,
                create_preimport_backup=(
                    self.create_preimport_backup
                ),
            )
            self.state.restore_result = result

            self._record(
                WizardStep.VALIDATING,
                WizardStatus.RUNNING,
                "Weryfikacja wyniku przywracania.",
            )
            self._validate_restore_result(result)

            migration = result.get(
                "migration",
                {},
            )
            executed = bool(
                migration.get("executed")
            )

            message = (
                "Profil przywrócono i "
                "zmigrowano poprawnie."
                if executed
                else "Profil przywrócono poprawnie."
            )

            self._record(
                WizardStep.COMPLETED,
                WizardStatus.SUCCESS,
                message,
            )
            return self.state

        except Exception as exc:
            self._fail(
                "Przywracanie profilu "
                "nie powiodło się.",
                exc,
            )
            raise

    def run(self) -> WizardState:
        """Wykonuje pełny proces jednym wywołaniem."""

        if self.state.step == WizardStep.COMPLETED:
            return self.state

        return self.execute()

    def _validate_restore_result(
        self,
        result: dict[str, Any],
    ) -> None:
        if not result.get("transactional"):
            raise ValueError(
                "Restore nie został wykonany "
                "transakcyjnie."
            )

        imported = result.get("imported")

        if not isinstance(imported, list):
            raise ValueError(
                "Restore zwrócił nieprawidłową "
                "listę importowanych elementów."
            )

        migration = result.get("migration")

        if not isinstance(migration, dict):
            raise ValueError(
                "Restore nie zwrócił raportu migracji."
            )

        if not migration.get("compatible", False):
            raise ValueError(
                "Raport restore wskazuje "
                "niezgodny profil."
            )

        schema_after = migration.get(
            "schema_after"
        )
        target_schema = migration.get(
            "target_schema_version"
        )

        if (
            schema_after is not None
            and target_schema is not None
            and int(schema_after)
            != int(target_schema)
        ):
            raise ValueError(
                "Schemat bazy po restore "
                "nie jest aktualny."
            )

        integrity = migration.get(
            "integrity_check"
        )

        if integrity not in {
            "ok",
            "not_applicable",
        }:
            raise ValueError(
                "Kontrola integralności "
                "po restore nie powiodła się."
            )

    def _fail(
        self,
        message: str,
        error: Exception,
    ) -> None:
        self.state.error = str(error)
        self._record(
            WizardStep.FAILED,
            WizardStatus.ERROR,
            f"{message} {error}",
        )
