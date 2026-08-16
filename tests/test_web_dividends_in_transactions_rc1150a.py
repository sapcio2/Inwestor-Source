from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace

from app.api.internal import InwestorAPI


class WebDividendsInTransactionsRC1150aTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE cash_operations(
                id INTEGER PRIMARY KEY,
                xtb_id TEXT NOT NULL UNIQUE,
                operation_time TEXT NOT NULL,
                operation_type TEXT NOT NULL,
                ticker TEXT,
                instrument TEXT,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                comment TEXT NOT NULL DEFAULT '',
                source_file TEXT NOT NULL
            );
            CREATE TABLE cash_operation_owners(
                cash_operation_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL
            );
            """
        )

    def tearDown(self):
        self.conn.close()

    def add(self, row_id, owner, op_type, ticker, amount, time,
            currency="PLN", account="A1", account_type="ZWYKŁY"):
        self.conn.execute(
            """
            INSERT INTO cash_operations(
                id,xtb_id,operation_time,operation_type,ticker,instrument,
                amount,currency,account_number,account_type,comment,source_file
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                row_id, f"x-{row_id}", time, op_type, ticker, f"{ticker} SA",
                amount, currency, account, account_type, "", "fixture.csv",
            ),
        )
        self.conn.execute(
            "INSERT INTO cash_operation_owners(cash_operation_id,user_id) "
            "VALUES(?,?)",
            (row_id, owner),
        )
        self.conn.commit()

    def call(self, user_id):
        api_like = SimpleNamespace(connection=self.conn)
        return InwestorAPI.transaction_dividends(
            api_like, user_id=user_id, limit=500
        )

    def test_dividend_and_tax_are_paired(self):
        self.add(1, 1, "Dividend", "PKO", 1228.0, "2026-08-13 12:04:50")
        self.add(2, 1, "Withholding tax", "PKO", -233.0, "2026-08-13 12:04:50")
        result = self.call(1)
        self.assertEqual(result["total"], 1)
        row = result["items"][0]
        self.assertEqual(row["gross"], 1228.0)
        self.assertEqual(row["tax"], -233.0)
        self.assertEqual(row["net"], 995.0)
        self.assertEqual(row["tax_operation_id"], 2)

    def test_same_company_same_day_is_aggregated(self):
        for row_id in (10, 12, 14):
            self.add(row_id, 1, "Dividend", "GPP", 30.0, "2026-07-02 09:59:24")
            self.add(row_id + 1, 1, "Withholding tax", "GPP", -5.7,
                     "2026-07-02 09:59:24")
        result = self.call(1)
        self.assertEqual(result["total"], 1)
        row = result["items"][0]
        self.assertEqual(row["operation_time"], "2026-07-02")
        self.assertEqual(round(row["gross"], 2), 90.0)
        self.assertEqual(round(row["tax"], 2), -17.1)
        self.assertEqual(round(row["net"], 2), 72.9)
        self.assertEqual(row["payment_count"], 3)

    def test_same_company_same_day_ike_and_regular_are_separate(self):
        self.add(
            60, 1, "Dividend", "GPP", 30.0, "2026-07-02 09:59:24",
            account="REG1", account_type="ZWYKŁY",
        )
        self.add(
            61, 1, "Dividend", "GPP", 40.0, "2026-07-02 10:01:00",
            account="IKE1", account_type="IKE",
        )
        result = self.call(1)
        self.assertEqual(result["total"], 2)
        self.assertEqual(
            {(row["account_type"], row["net"]) for row in result["items"]},
            {("ZWYKŁY", 30.0), ("IKE", 40.0)},
        )

    def test_different_company_same_day_stays_separate(self):
        self.add(70, 1, "Dividend", "GPP", 30.0, "2026-07-02 09:59:24")
        self.add(71, 1, "Dividend", "ENA", 40.0, "2026-07-02 10:05:00")
        result = self.call(1)
        self.assertEqual(result["total"], 2)
        self.assertEqual(
            {row["ticker"] for row in result["items"]},
            {"GPP", "ENA"},
        )

    def test_ike_without_tax(self):
        self.add(
            20, 1, "Dividend", "ENA", 28.0, "2026-07-02 09:56:00",
            account="IKE1", account_type="IKE",
        )
        row = self.call(1)["items"][0]
        self.assertEqual(row["tax"], 0.0)
        self.assertEqual(row["net"], 28.0)

    def test_user_isolation(self):
        self.add(30, 1, "Dividend", "AAA", 100.0, "2026-01-01 10:00:00")
        self.add(31, 2, "Dividend", "BBB", 200.0, "2026-01-01 10:00:00")
        self.assertEqual([r["ticker"] for r in self.call(1)["items"]], ["AAA"])
        self.assertEqual([r["ticker"] for r in self.call(2)["items"]], ["BBB"])

    def test_totals_are_per_currency(self):
        self.add(40, 1, "Dividend", "PKO", 100.0, "2026-01-01 10:00:00")
        self.add(
            41, 1, "Dividend", "AAPL", 10.0, "2026-01-02 10:00:00",
            currency="USD",
        )
        totals = self.call(1)["totals_by_currency"]
        self.assertEqual(totals["PLN"]["net"], 100.0)
        self.assertEqual(totals["USD"]["net"], 10.0)

    def test_backend_route_is_current_user_scoped(self):
        route = Path("app/backend/routes/transactions.py").read_text(
            encoding="utf-8"
        )
        deps = Path("app/backend/dependencies.py").read_text(encoding="utf-8")
        self.assertIn('operation_id="transactions.dividends"', route)
        self.assertIn("api.transaction_dividends(", route)
        self.assertIn('user_id=int(identity.user["id"])', route)
        self.assertIn("def transaction_dividends(", deps)

    def test_frontend_uses_internal_subview(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/transactions.js").read_text(encoding="utf-8")
        api = Path("app/frontend/api.js").read_text(encoding="utf-8")
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn('data-transactions-mode="trades"', index)
        self.assertIn('data-transactions-mode="dividends"', index)
        self.assertIn('id="transactions-dividends-panel"', index)
        self.assertNotIn('data-view-target="dividends-view"', index)
        self.assertIn(
            'requestJson("/api/v1/transactions/dividends?limit=500")',
            api,
        )
        self.assertIn("renderDividends()", js)
        self.assertIn("totals_by_currency", js)
        self.assertIn(".transactions-mode-switch", css)


if __name__ == "__main__":
    unittest.main()
