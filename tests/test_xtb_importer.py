import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.services.account_type import AccountType
from app.importers.xtb import import_file


class XtbImporterTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")

        self.conn.executescript(
            """
            CREATE TABLE instruments (
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL
            );

            CREATE TABLE trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                xtb_id TEXT NOT NULL UNIQUE,
                trade_time TEXT NOT NULL,
                side TEXT NOT NULL,
                ticker TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL DEFAULT 0,
                fee REAL NOT NULL DEFAULT 0,
                account_number TEXT NOT NULL,
                account_type TEXT NOT NULL,
                source_file TEXT NOT NULL,
                comment TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE cash_operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                xtb_id TEXT NOT NULL UNIQUE,
                operation_time TEXT NOT NULL,
                operation_type TEXT NOT NULL,
                ticker TEXT,
                instrument TEXT NOT NULL,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                account_number TEXT NOT NULL,
                account_type TEXT NOT NULL,
                comment TEXT NOT NULL,
                source_file TEXT NOT NULL
            );

            CREATE TABLE imports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_file TEXT NOT NULL,
                imported_at TEXT NOT NULL,
                imported_trades INTEGER NOT NULL,
                imported_cash_operations INTEGER NOT NULL,
                account_number TEXT NOT NULL,
                account_type TEXT NOT NULL
            );
            """
        )

    def tearDown(self):
        self.conn.close()

    def _insert_existing_trade(
        self,
        *,
        xtb_id,
        trade_time,
        ticker,
        quantity,
        price,
        amount,
        comment,
    ):
        self.conn.execute(
            """
            INSERT INTO instruments(
                ticker,
                ticker_full,
                name,
                market,
                currency
            )
            VALUES(?,?,?,?,?)
            ON CONFLICT(ticker) DO NOTHING
            """,
            (ticker, f"{ticker}.PL", ticker, "GPW", "PLN"),
        )

        self.conn.execute(
            """
            INSERT INTO trades(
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
                "SELL",
                ticker,
                quantity,
                price,
                amount,
                "54695441",
                AccountType.ORDINARY,
                "old.csv",
                comment,
            ),
        )

        self.conn.commit()

    def test_changed_xtb_id_does_not_duplicate_historical_trade(self):
        comment = "CLOSE BUY 50 @ 66.04"

        self._insert_existing_trade(
            xtb_id="1336412801",
            trade_time="2026-06-30 14:26:07",
            ticker="PZU",
            quantity=50,
            price=66.04,
            amount=3302.00,
            comment=comment,
        )

        rows = [
            {
                "Type": "Stock sell",
                "ID": "1336412802",
                "Time": "2026-06-30 14:26:07",
                "Ticker": "PZU.PL",
                "Instrument": "PZU",
                "Amount": "3302.00",
                "Comment": comment,
            }
        ]

        with patch(
            "app.importers.xtb.read_report",
            return_value=(
                "54695441",
                AccountType.ORDINARY,
                rows,
            ),
        ):
            result = import_file(self.conn, Path("new.csv"))

        count = self.conn.execute(
            "SELECT COUNT(*) FROM trades"
        ).fetchone()[0]

        self.assertEqual(result["trades"], 0)
        self.assertEqual(count, 1)

    def test_importer_preserves_number_of_identical_executions(self):
        comment = "CLOSE BUY 5/10 @ 210.00"

        self._insert_existing_trade(
            xtb_id="old-id",
            trade_time="2026-06-16 13:30:59",
            ticker="NVDA",
            quantity=5,
            price=210.00,
            amount=4000.00,
            comment=comment,
        )

        rows = [
            {
                "Type": "Stock sell",
                "ID": "new-id-1",
                "Time": "2026-06-16 13:30:59",
                "Ticker": "NVDA.US",
                "Instrument": "NVIDIA",
                "Amount": "4000.00",
                "Comment": comment,
            },
            {
                "Type": "Stock sell",
                "ID": "new-id-2",
                "Time": "2026-06-16 13:30:59",
                "Ticker": "NVDA.US",
                "Instrument": "NVIDIA",
                "Amount": "4000.00",
                "Comment": comment,
            },
        ]

        with patch(
            "app.importers.xtb.read_report",
            return_value=(
                "54695441",
                AccountType.ORDINARY,
                rows,
            ),
        ):
            result = import_file(self.conn, Path("new.csv"))

        count = self.conn.execute(
            "SELECT COUNT(*) FROM trades"
        ).fetchone()[0]

        self.assertEqual(result["trades"], 1)
        self.assertEqual(count, 2)

    def test_new_daily_transactions_are_imported(self):
        rows = [
            {
                "Type": "Stock sell",
                "ID": "dino-1",
                "Time": "2026-07-27 14:31:13",
                "Ticker": "DNP.PL",
                "Instrument": "Dino Polska",
                "Amount": "1493.00",
                "Comment": "CLOSE BUY 50/200 @ 29.860",
            },
            {
                "Type": "Stock purchase",
                "ID": "nvda-1",
                "Time": "2026-07-27 14:35:44",
                "Ticker": "NVDA.US",
                "Instrument": "NVIDIA",
                "Amount": "-3796.30",
                "Comment": "OPEN BUY 5 @ 198.65",
            },
            {
                "Type": "Stock purchase",
                "ID": "nvda-2",
                "Time": "2026-07-27 15:10:04",
                "Ticker": "NVDA.US",
                "Instrument": "NVIDIA",
                "Amount": "-2269.56",
                "Comment": "OPEN BUY 3 @ 198.00",
            },
        ]

        with patch(
            "app.importers.xtb.read_report",
            return_value=(
                "54695441",
                AccountType.ORDINARY,
                rows,
            ),
        ):
            result = import_file(self.conn, Path("today.csv"))

        count = self.conn.execute(
            "SELECT COUNT(*) FROM trades"
        ).fetchone()[0]

        self.assertEqual(result["trades"], 3)
        self.assertEqual(count, 3)

    def test_imports_both_xtb_etf_sale_operation_names(self):
        rows = [
            {
                "Type": "Stock/ETF sale",
                "ID": "etf-sale-1",
                "Time": "2026-12-18 10:00:00",
                "Ticker": "PZU.PL",
                "Instrument": "PZU",
                "Amount": "200.00",
                "Comment": "CLOSE BUY 10 @ 20.00",
            },
            {
                "Type": "Stocks/ETF sale",
                "ID": "etf-sale-2",
                "Time": "2026-12-18 10:01:00",
                "Ticker": "PZU.PL",
                "Instrument": "PZU",
                "Amount": "100.00",
                "Comment": "CLOSE BUY 5 @ 20.00",
            },
        ]

        with patch(
            "app.importers.xtb.read_report",
            return_value=("54695441", AccountType.ORDINARY, rows),
        ):
            result = import_file(self.conn, Path("etf_sales.csv"))

        trades = self.conn.execute(
            "SELECT side, quantity FROM trades ORDER BY xtb_id"
        ).fetchall()

        self.assertEqual(result["trades"], 2)
        self.assertEqual(trades, [("SELL", 10.0), ("SELL", 5.0)])

if __name__ == "__main__":
    unittest.main()
