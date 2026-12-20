from __future__ import annotations

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from app.importers.xtb import import_file, read_report

MAX_XTB_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_SUFFIXES = {".csv", ".xlsx"}
TRADE_TYPES = {"Stock purchase", "Stock sell", "Stock/ETF sale", "Stocks/ETF sale"}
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



def _table_max_id(connection, table: str) -> int:
    row = connection.execute(
        f"SELECT COALESCE(MAX(id), 0) FROM {table}"
    ).fetchone()
    return int(row[0] if row else 0)


def _ownership_baseline(connection) -> dict[str, int]:
    return {
        "imports": _table_max_id(connection, "imports"),
        "trades": _table_max_id(connection, "trades"),
        "cash_operations": _table_max_id(connection, "cash_operations"),
    }


def _assign_new_import_ownership(
    connection,
    *,
    user_id: int,
    baseline: dict[str, int],
) -> dict[str, int]:
    mapping = (
        ("imports", "import_owners", "import_id"),
        ("trades", "trade_owners", "trade_id"),
        ("cash_operations", "cash_operation_owners", "cash_operation_id"),
    )
    assigned: dict[str, int] = {}

    for parent, owners, owner_id in mapping:
        before = int(baseline.get(parent, 0))
        cursor = connection.execute(
            f"INSERT OR IGNORE INTO {owners}({owner_id}, user_id) "
            f"SELECT id, ? FROM {parent} "
            f"WHERE id > ? "
            f"AND NOT EXISTS ("
            f"SELECT 1 FROM {owners} existing "
            f"WHERE existing.{owner_id} = {parent}.id"
            f")",
            (int(user_id), before),
        )
        assigned[parent] = max(int(cursor.rowcount or 0), 0)

    connection.commit()
    return assigned


def import_report(
    connection,
    filename: str,
    content: bytes,
    *,
    user_id: int | None = None,
) -> dict[str, Any]:
    preview = preview_report(filename, content)
    if not preview["ready"]:
        raise ValueError("Raport XTB nie jest gotowy do importu.")

    def run(path: Path) -> dict[str, Any]:
        baseline = _ownership_baseline(connection) if user_id is not None else None
        result = import_file(connection, path)

        ownership = {}
        if user_id is not None and baseline is not None:
            ownership = _assign_new_import_ownership(
                connection,
                user_id=int(user_id),
                baseline=baseline,
            )

        return {
            **result,
            "account_number": preview["account_number"],
            "account_type": preview["account_type"],
            "source_rows": preview["row_count"],
            "warnings": preview["warnings"],
            "ownership": ownership,
        }
    return _with_temp_report(filename, content, run)
