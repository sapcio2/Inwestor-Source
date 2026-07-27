
import csv, re
from collections import Counter
from datetime import datetime
from pathlib import Path
from app.core.services.account_type import AccountType

TRADE_RE = re.compile(
    r"(?P<action>OPEN|CLOSE)\s+BUY\s+"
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

def read_report(path: Path):
    sample=path.read_text(encoding="utf-8-sig",errors="ignore")[:10000]
    try:
        delimiter=csv.Sniffer().sniff(sample,delimiters=",;\t").delimiter
    except csv.Error:
        delimiter=","
    with path.open("r",newline="",encoding="utf-8-sig",errors="ignore") as f:
        rows=list(csv.reader(f,delimiter=delimiter))

    account_number=""
    for row in rows[:20]:
        if row and str(row[0]).strip().lower()=="account number":
            account_number=str(row[1]).strip() if len(row)>1 else ""
            break
    account_type = (
        AccountType.IKE
        if "IKE" in path.name.upper()
        else AccountType.ORDINARY
    )

    required={"type","ticker","instrument","time","amount","id","comment"}
    header_index=None
    for i,row in enumerate(rows):
        if required.issubset({str(v).strip().lower() for v in row}):
            header_index=i
            break
    if header_index is None:
        raise ValueError("Nie znaleziono sekcji Cash Operations.")

    headers=[str(v).strip() for v in rows[header_index]]
    data=[]
    for values in rows[header_index+1:]:
        if not any(str(v).strip() for v in values):
            continue
        padded=values+[""]*max(0,len(headers)-len(values))
        data.append(dict(zip(headers,padded)))
    return account_number,account_type,data

def _account_type_value(account_type):
    """Zwraca tekstową wartość typu rachunku."""
    return getattr(account_type, "value", str(account_type))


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

        if op in {"Stock purchase", "Stock sell"}:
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
            _, currency = infer_market_currency(ticker_full)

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
