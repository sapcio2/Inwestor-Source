from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tempfile

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import FileResponse

from app.backend.authorization import administrator
from app.ui.backup_center_model import inspect_backup_file
from app.services.profile_manager import EXPORTS_DIR, export_profile, import_profile

router = APIRouter(
    prefix="/api/v1/profile-backup",
    tags=["Profile Backup"],
    dependencies=[Depends(administrator)],
)


def _safe_download_name() -> str:
    return datetime.now().strftime("Inwestor_%Y-%m-%d_%H-%M-%S.inv")


@router.post(
    "/export",
    summary="Utwórz backup profilu",
    description=(
        "Tworzy pełny backup profilu Inwestora w formacie .inv "
        "i zwraca go jako plik do pobrania. Operacja jest dostępna "
        "wyłącznie dla administratora."
    ),
)
def create_profile_backup() -> FileResponse:
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    path = EXPORTS_DIR / _safe_download_name()
    result = export_profile(
        path,
        include_reports=True,
        include_backups=False,
        include_xtb=True,
        include_logs=False,
    )
    output = Path(result["path"])
    return FileResponse(
        output,
        media_type="application/octet-stream",
        filename=output.name,
    )


@router.post(
    "/inspect",
    summary="Sprawdź backup profilu",
    description=(
        "Sprawdza przesłany backup .inv bez modyfikowania danych. "
        "Zwraca informacje o zgodności wersji, schematu i ewentualnej "
        "konieczności migracji."
    ),
)
async def inspect_uploaded_profile(request: Request) -> dict:
    data = await request.body()
    if not data:
        raise HTTPException(status_code=400, detail="Nie przesłano pliku backupu.")
    with tempfile.TemporaryDirectory(prefix="inwestor_web_inspect_") as tmp:
        source = Path(tmp) / "upload.inv"
        source.write_bytes(data)
        inspection = inspect_backup_file(source)
        return {
            "status": inspection.status,
            "status_label": inspection.status_label,
            "compatible": inspection.compatible,
            "migration_required": inspection.migration_required,
            "app_version": inspection.app_version,
            "schema_version": inspection.schema_version,
            "target_schema_version": inspection.target_schema_version,
            "created_at": inspection.created_at,
            "profile_id": inspection.profile_id,
            "file_count": inspection.file_count,
            "reason": inspection.reason,
        }


@router.post(
    "/restore",
    summary="Przywróć backup profilu",
    description=(
        "Przywraca przesłany backup .inv po wcześniejszej walidacji "
        "zgodności. Operacja wymaga jawnego nagłówka potwierdzającego "
        "RESTORE i tworzy backup bezpieczeństwa przed odtworzeniem."
    ),
)
async def restore_uploaded_profile(
    request: Request,
    x_inwestor_restore_confirm: str | None = Header(default=None),
) -> dict:
    if x_inwestor_restore_confirm != "RESTORE":
        raise HTTPException(status_code=409, detail="Brak potwierdzenia RESTORE.")
    data = await request.body()
    if not data:
        raise HTTPException(status_code=400, detail="Nie przesłano pliku backupu.")
    with tempfile.TemporaryDirectory(prefix="inwestor_web_restore_") as tmp:
        source = Path(tmp) / "upload.inv"
        source.write_bytes(data)
        inspection = inspect_backup_file(source)
        if not inspection.compatible:
            raise HTTPException(status_code=422, detail=inspection.reason or inspection.status_label)
        try:
            result = import_profile(
                source,
                replace_database=True,
                import_reports=True,
                import_backups=False,
                import_xtb=True,
                create_preimport_backup=True,
            )
        except (ValueError, FileNotFoundError, FileExistsError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "ok": True,
        "transactional": bool(result.get("transactional")),
        "imported": list(result.get("imported", [])),
        "preimport_backup": str(result.get("preimport_backup") or ""),
        "migration": result.get("migration", {}),
        "session_relogin_required": True,
        "reload_after_restore": True,
        "message": (
            "Backup został przywrócony. Bieżąca sesja należy do "
            "poprzedniego profilu. Zaloguj się ponownie do "
            "przywróconego profilu."
        ),
    }
