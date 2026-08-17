from pathlib import Path
import sqlite3
import unittest

from app.importers.xtb import (
    _cash_operation_settlement_currency,
    _report_settlement_currency,
    repair_cash_operation_settlement_currencies,
)


class XTBCashOperationSettlementCurrencyRC1170cFix6Tests(unittest.TestCase):
    def test_pln_report_controls_cash_operation_currency_for_us_stock(self):
        path = Path("PLN_54695441_2026-07-13_2026-08-13.xlsx")
        self.assertEqual(_report_settlement_currency(path), "PLN")
        self.assertEqual(_cash_operation_settlement_currency(path, "AAPL.US"), "PLN")

    def test_usd_report_remains_usd(self):
        path = Path("USD_12345678_2026-07-13_2026-08-13.xlsx")
        self.assertEqual(_cash_operation_settlement_currency(path, "AAPL.US"), "USD")

    def test_unknown_legacy_filename_keeps_market_fallback(self):
        self.assertEqual(
            _cash_operation_settlement_currency(Path("legacy_report.xlsx"), "AAPL.US"),
            "USD",
        )

    def test_repair_corrects_existing_aapl_cash_rows_from_pln_report(self):
        conn = sqlite3.connect(":memory:")
        conn.execute(
            """
            CREATE TABLE cash_operations (
                id INTEGER PRIMARY KEY,
                operation_type TEXT,
                ticker TEXT,
                amount REAL,
                currency TEXT NOT NULL,
                source_file TEXT NOT NULL
            )
            """
        )
        conn.executemany(
            """
            INSERT INTO cash_operations(
                id, operation_type, ticker, amount, currency, source_file
            ) VALUES(?,?,?,?,?,?)
            """,
            [
                (1, "Dividend", "AAPL", 15.06, "USD", "PLN_54695441_2026-07-13_2026-08-13.xlsx"),
                (2, "Withholding tax", "AAPL", -2.26, "USD", "PLN_54695441_2026-07-13_2026-08-13.xlsx"),
                (3, "Dividend", "AAPL", 4.32, "USD", "USD_12345678_2026-07-13_2026-08-13.xlsx"),
            ],
        )

        self.assertEqual(repair_cash_operation_settlement_currencies(conn), 2)
        rows = conn.execute("SELECT id, currency FROM cash_operations ORDER BY id").fetchall()
        self.assertEqual(rows, [(1, "PLN"), (2, "PLN"), (3, "USD")])
        self.assertEqual(repair_cash_operation_settlement_currencies(conn), 0)

    def test_trade_currency_inference_is_not_replaced(self):
        source = Path("app/importers/xtb.py").read_text(encoding="utf-8")
        self.assertIn("market, currency = infer_market_currency(ticker_full)", source)
        self.assertIn(
            "currency = _cash_operation_settlement_currency(path, ticker_full)",
            source,
        )


if __name__ == "__main__":
    unittest.main()
