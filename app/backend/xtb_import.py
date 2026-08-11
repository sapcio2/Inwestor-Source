from __future__ import annotations

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from app.importers.xtb import import_file, read_report

MAX_XTB_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_SUFFIXES = {".csv", ".xlsx"}
TRADE_TYPES = {"Stock purchase", "Stock sell"}
CASH_TYPES = {
    "Deposit", "IKE deposit", "Withdrawal", "Dividend",
    "Withholding tax", "Free funds interest", "Free funds interest tax",
}


def validate_upload(filename: str, content: bytes) -> str:
    safe_name = Path(str(filename or "").strip()).name
    if not safe_name:
        raise ValueError("Brak nazwy pliku XTB.")
    if Path(safe_name).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Raport XTB musi być plikiem CSV lub XLSX.")
    if not content:
        raise ValueError("Przesłany plik jest pusty.")
    if len(content) > MAX_XTB_UPLOAD_BYTES:
        raise ValueError("Plik XTB przekracza limit 10 MB.")
    return safe_name


def _with_temp_report(filename: str, content: bytes, callback):
    safe_name = validate_upload(filename, content)
    with TemporaryDirectory(prefix="inwestor_xtb_") as directory:
        path = Path(directory) / safe_name
        path.write_bytes(content)
        return callback(path)


def preview_report(filename: str, content: bytes) -> dict[str, Any]:
    def build(path: Path) -> dict[str, Any]:
        account_number, account_type, rows = read_report(path)
        operations = Counter(str(row.get("Type", "")).strip() for row in rows)
        trade_rows = sum(operations[name] for name in TRADE_TYPES)
        cash_rows = sum(operations[name] for name in CASH_TYPES)
        unsupported = sorted(
            name for name, count in operations.items()
            if name and count and name not in TRADE_TYPES | CASH_TYPES
        )
        warnings: list[str] = []
        if not account_number:
            warnings.append("Nie wykryto numeru rachunku w raporcie.")
        if trade_rows + cash_rows == 0:
            warnings.append("Raport nie zawiera obsługiwanych operacji.")
        if unsupported:
            warnings.append(
                "Pominięte typy operacji: " + ", ".join(unsupported[:8])
            )
        return {
            "file": path.name,
            "size_bytes": len(content),
            "account_number": account_number,
            "account_type": getattr(account_type, "value", str(account_type)),
            "row_count": len(rows),
            "trade_rows": trade_rows,
            "cash_rows": cash_rows,
            "operation_types": [
                {"name": name or "Brak typu", "count": count}
                for name, count in sorted(operations.items()) if count
            ],
            "warnings": warnings,
            "ready": bool(account_number and trade_rows + cash_rows > 0),
        }
    return _with_temp_report(filename, content, build)


def import_report(connection, filename: str, content: bytes) -> dict[str, Any]:
    preview = preview_report(filename, content)
    if not preview["ready"]:
        raise ValueError("Raport XTB nie jest gotowy do importu.")

    def run(path: Path) -> dict[str, Any]:
        result = import_file(connection, path)
        return {
            **result,
            "account_number": preview["account_number"],
            "account_type": preview["account_type"],
            "source_rows": preview["row_count"],
            "warnings": preview["warnings"],
        }
    return _with_temp_report(filename, content, run)
