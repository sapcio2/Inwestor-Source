
import csv, re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from collections import Counter
from datetime import datetime
from pathlib import Path
from app.core.services.account_type import AccountType

TRADE_RE = re.compile(
    r"(?P<action>OPEN|CLOSE)\s+BUY\s+"
    r"(?:(?P<comment_ticker>[A-Z0-9._-]+)\s+)?"
    r"(?P<qty>\d+(?:[.,]\d+)?)"
    r"(?:/(?P<order_qty>\d+(?:[.,]\d+)?))?"
    r"\s*@\s*(?P<price>\d+(?:[.,]\d+)?)",
    re.IGNORECASE,
)

def parse_float(value):
    if value is None:
        return 0.0
    text = str(value).strip().replace("\xa0","").replace(" ","")
    if not text:
        return 0.0
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".","").replace(",",".")
        else:
            text = text.replace(",","")
    else:
        text = text.replace(",",".")
    try:
        return float(text)
    except ValueError:
        return 0.0

def infer_market_currency(ticker_full):
    v=ticker_full.upper().strip()
    if v.endswith(".PL"): return "GPW","PLN"
    if v.endswith(".US"): return "USA","USD"
    if v.endswith(".DE"): return "XETRA","EUR"
    return "INNY","PLN"

def clean_ticker(ticker_full):
    v=ticker_full.upper().strip()
    for suffix in (".PL",".US",".DE"):
        if v.endswith(suffix):
            return v[:-len(suffix)]
    return v

_XLSX_MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_XLSX_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
_XLSX_DOC_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _xlsx_column_index(reference):
    letters = ""
    for char in str(reference or ""):
        if char.isalpha():
            letters += char
        else:
            break
    index = 0
    for char in letters.upper():
        index = index * 26 + (ord(char) - 64)
    return max(0, index - 1)


def _xlsx_shared_strings(archive):
    name = "xl/sharedStrings.xml"
    if name not in archive.namelist():
        return []
    root = ET.fromstring(archive.read(name))
    result = []
    for item in root.findall(f"{{{_XLSX_MAIN_NS}}}si"):
        result.append("".join(
            node.text or ""
            for node in item.findall(f".//{{{_XLSX_MAIN_NS}}}t")
        ))
    return result


def _xlsx_sheet_paths(archive):
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    relations = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    relation_map = {
        item.attrib["Id"]: item.attrib["Target"]
        for item in relations.findall(f"{{{_XLSX_REL_NS}}}Relationship")
    }
    result = {}
    for sheet in workbook.findall(f".//{{{_XLSX_MAIN_NS}}}sheet"):
        name = str(sheet.attrib.get("name", "")).strip()
        relation_id = sheet.attrib.get(f"{{{_XLSX_DOC_REL_NS}}}id", "")
        target = relation_map.get(relation_id, "")
        if target.startswith("/"):
            target = target.lstrip("/")
        elif not target.startswith("xl/"):
            target = "xl/" + target.lstrip("./")
        if name and target:
            result[name] = target
    return result


def _xlsx_cell_value(cell, shared_strings):
    cell_type = cell.attrib.get("t", "")
    if cell_type == "inlineStr":
        return "".join(
            node.text or ""
            for node in cell.findall(f".//{{{_XLSX_MAIN_NS}}}t")
        )
    value = cell.find(f"{{{_XLSX_MAIN_NS}}}v")
    if value is None:
        return ""
    raw = value.text or ""
    if cell_type == "s":
        try:
            return shared_strings[int(raw)]
        except (ValueError, IndexError):
            return raw
    if cell_type == "b":
        return "TRUE" if raw == "1" else "FALSE"
    return raw


def _xlsx_sheet_rows(path: Path, sheet_name: str):
    try:
        archive = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as error:
        raise ValueError("Nie udało się otworzyć raportu XLSX XTB.") from error
    with archive:
        try:
            shared_strings = _xlsx_shared_strings(archive)
            sheet_paths = _xlsx_sheet_paths(archive)
            sheet_path = sheet_paths[sheet_name]
            root = ET.fromstring(archive.read(sheet_path))
        except (KeyError, ET.ParseError) as error:
            raise ValueError(
                f"Raport XLSX XTB nie zawiera poprawnego arkusza {sheet_name}."
            ) from error
        rows = []
        for row in root.findall(
            f".//{{{_XLSX_MAIN_NS}}}sheetData/{{{_XLSX_MAIN_NS}}}row"
        ):
            values = []
            for cell in row.findall(f"{{{_XLSX_MAIN_NS}}}c"):
                column_index = _xlsx_column_index(cell.attrib.get("r", ""))
                while len(values) <= column_index:
                    values.append("")
                values[column_index] = _xlsx_cell_value(cell, shared_strings)
            rows.append(values)
        return rows


def _xlsx_excel_datetime(value):
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        serial = float(text)
    except ValueError:
        return text
    parsed = datetime(1899, 12, 30) + timedelta(days=serial)
    return parsed.strftime("%Y-%m-%d %H:%M:%S")


def _rows_to_xtb_report(rows, path: Path, *, xlsx=False):
    account_number = ""
    for row in rows[:20]:
        if row and str(row[0]).strip().lower() == "account number":
            account_number = str(row[1]).strip() if len(row) > 1 else ""
            break

    required = {"type", "ticker", "instrument", "time", "amount", "id", "comment"}
    header_index = None
    for index, row in enumerate(rows):
        if required.issubset({str(value).strip().lower() for value in row}):
            header_index = index
            break
    if header_index is None:
        raise ValueError("Nie znaleziono sekcji Cash Operations.")

    headers = [str(value).strip() for value in rows[header_index]]
    data = []
    for values in rows[header_index + 1:]:
        if not any(str(value).strip() for value in values):
            continue
        padded = list(values) + [""] * max(0, len(headers) - len(values))
        record = dict(zip(headers, padded))
        if xlsx and "Time" in record:
            record["Time"] = _xlsx_excel_datetime(record.get("Time"))
        for key, value in list(record.items()):
            if value is None:
                record[key] = ""
            elif not isinstance(value, str):
                record[key] = str(value)
        data.append(record)

    products = {
        str(row.get("Product", "")).strip().upper()
        for row in data
        if str(row.get("Product", "")).strip()
    }
    account_type = (
        AccountType.IKE
        if "IKE" in products or "IKE" in path.name.upper()
        else AccountType.ORDINARY
    )
    return account_number, account_type, data


def _read_csv_report(path: Path):
    sample = path.read_text(encoding="utf-8-sig", errors="ignore")[:10000]
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
    except csv.Error:
        delimiter = ","
    with path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
        errors="ignore",
    ) as file:
        rows = list(csv.reader(file, delimiter=delimiter))
    return _rows_to_xtb_report(rows, path)


def _read_xlsx_report(path: Path):
    rows = _xlsx_sheet_rows(path, "Cash Operations")
    return _rows_to_xtb_report(rows, path, xlsx=True)


def read_report(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        return _read_xlsx_report(path)
    if suffix == ".csv":
        return _read_csv_report(path)
    raise ValueError("Raport XTB musi być plikiem CSV lub XLSX.")


def _account_type_value(account_type):
    """Zwraca tekstową wartość typu rachunku."""
    return getattr(account_type, "value", str(account_type))


def _report_settlement_currency(path: Path) -> str:
    """Waluta kwot pieniężnych raportu XTB wynikająca z nazwy pliku."""
    name = Path(path).name.upper()
    match = re.match(r"^(PLN|USD|EUR|GBP|CHF)(?:_|-)", name)
    return match.group(1) if match else ""


def _cash_operation_settlement_currency(path: Path, ticker_full: str) -> str:
    """Waluta zaksięgowanej operacji gotówkowej, nie waluta instrumentu."""
    report_currency = _report_settlement_currency(path)
    if report_currency:
        return report_currency

    _, market_currency = infer_market_currency(ticker_full)
    return market_currency or "PLN"


def repair_cash_operation_settlement_currencies(conn) -> int:
    """Idempotentnie koryguje legacy cash_operations na walutę raportu."""
    try:
        rows = conn.execute(
            """
            SELECT id, source_file, currency
            FROM cash_operations
            WHERE COALESCE(source_file, '') <> ''
            """
        ).fetchall()
    except Exception:
        return 0

    changed = 0
    for row in rows:
        row_id, source_file, current_currency = row[0], row[1], row[2]
        report_currency = _report_settlement_currency(Path(str(source_file)))
        if not report_currency:
            continue
        if str(current_currency or "").strip().upper() == report_currency:
            continue

        conn.execute(
            "UPDATE cash_operations SET currency = ? WHERE id = ?",
            (report_currency, row_id),
        )
        changed += 1

    return changed


def _trade_signature(
    account_number,
    account_type,
    trade_time,
    side,
    ticker,
    quantity,
    price,
    amount,
    comment,
):
    """
    Stabilny podpis ekonomiczny transakcji.

    XTB potrafi zmieniać ID historycznych transakcji w kolejnych raportach,
    dlatego samo xtb_id nie wystarcza do wykrywania duplikatów.
    """
    return (
        str(account_number).strip(),
        _account_type_value(account_type).strip(),
        str(trade_time).strip(),
        str(side).strip().upper(),
        str(ticker).strip().upper(),
        round(float(quantity), 8),
        round(float(price), 8),
        round(float(amount), 8),
        str(comment).strip(),
    )


def import_file(conn, path: Path):
    account_number, account_type, rows = read_report(path)
    account_type_value = _account_type_value(account_type)
    repair_cash_operation_settlement_currencies(conn)
    trades = 0
    cash = 0

    existing_trade_counts = Counter()

    for existing in conn.execute(
        """
        SELECT
            trade_time,
            side,
            ticker,
            quantity,
            price,
            amount,
            comment
        FROM trades
        WHERE account_number = ?
          AND account_type = ?
        """,
        (account_number, account_type_value),
    ):
        signature = _trade_signature(
            account_number,
            account_type_value,
            existing[0],
            existing[1],
            existing[2],
            existing[3],
            existing[4],
            existing[5],
            existing[6],
        )
        existing_trade_counts[signature] += 1

    report_trade_counts = Counter()

    for row in rows:
        op = row.get("Type", "").strip()
        xtb_id = row.get("ID", "").strip()
        ticker_full = row.get("Ticker", "").strip().upper()
        comment = row.get("Comment", "").strip()

        if op in {"Stock purchase", "Stock sell", "Stock/ETF sale", "Stocks/ETF sale"}:
            match = TRADE_RE.search(comment)

            if not match or not xtb_id:
                continue

            ticker = clean_ticker(ticker_full)
            market, currency = infer_market_currency(ticker_full)
            qty = parse_float(match.group("qty"))
            price = parse_float(match.group("price"))
            amount = parse_float(row.get("Amount"))
            trade_time = row.get("Time", "").strip()
            side = "BUY" if op == "Stock purchase" else "SELL"

            if qty <= 0 or price <= 0:
                continue

            signature = _trade_signature(
                account_number,
                account_type_value,
                trade_time,
                side,
                ticker,
                qty,
                price,
                amount,
                comment,
            )

            report_trade_counts[signature] += 1

            # Raport może zawierać historyczną transakcję z nowym xtb_id.
            # Dopisujemy tylko nadwyżkę liczby wystąpień względem bazy.
            if (
                report_trade_counts[signature]
                <= existing_trade_counts[signature]
            ):
                continue

            conn.execute(
                """
                INSERT INTO instruments(
                    ticker,
                    ticker_full,
                    name,
                    market,
                    currency
                )
                VALUES(?,?,?,?,?)
                ON CONFLICT(ticker) DO UPDATE SET
                    ticker_full = excluded.ticker_full,
                    name = excluded.name,
                    market = excluded.market,
                    currency = excluded.currency
                """,
                (
                    ticker,
                    ticker_full,
                    row.get("Instrument", "").strip() or ticker,
                    market,
                    currency,
                ),
            )

            cur = conn.execute(
                """
                INSERT OR IGNORE INTO trades(
                    xtb_id,
                    trade_time,
                    side,
                    ticker,
                    quantity,
                    price,
                    amount,
                    fee,
                    account_number,
                    account_type,
                    source_file,
                    comment
                )
                VALUES(?,?,?,?,?,?,?,0,?,?,?,?)
                """,
                (
                    xtb_id,
                    trade_time,
                    side,
                    ticker,
                    qty,
                    price,
                    amount,
                    account_number,
                    account_type_value,
                    path.name,
                    comment,
                ),
            )

            trades += int(bool(cur.rowcount))
            continue

        operation_map = {
            "Deposit": "Deposit",
            "IKE deposit": "Deposit",
            "Withdrawal": "Withdrawal",
            "Dividend": "Dividend",
            "Withholding tax": "Withholding tax",
            "Free funds interest": "Free funds interest",
            "Free funds interest tax": "Free funds interest tax",
        }

        normalized_operation = operation_map.get(op)

        if normalized_operation and xtb_id:
            currency = _cash_operation_settlement_currency(path, ticker_full)

            cur = conn.execute(
                """
                INSERT OR IGNORE INTO cash_operations(
                    xtb_id,
                    operation_time,
                    operation_type,
                    ticker,
                    instrument,
                    amount,
                    currency,
                    account_number,
                    account_type,
                    comment,
                    source_file
                )
                VALUES(?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    xtb_id,
                    row.get("Time", "").strip(),
                    normalized_operation,
                    clean_ticker(ticker_full) if ticker_full else None,
                    row.get("Instrument", "").strip(),
                    parse_float(row.get("Amount")),
                    currency or "PLN",
                    account_number,
                    account_type_value,
                    comment,
                    path.name,
                ),
            )

            cash += int(bool(cur.rowcount))

    conn.execute(
        """
        INSERT INTO imports(
            source_file,
            imported_at,
            imported_trades,
            imported_cash_operations,
            account_number,
            account_type
        )
        VALUES(?,?,?,?,?,?)
        """,
        (
            path.name,
            datetime.now().isoformat(timespec="seconds"),
            trades,
            cash,
            account_number,
            account_type_value,
        ),
    )

    conn.commit()

    return {
        "file": path.name,
        "trades": trades,
        "cash": cash,
    }
