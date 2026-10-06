import sqlite3
import unittest

from app.backend.financial_health import (
    financial_health_context,
    load_statement_pair,
)


SCHEMA = """
CREATE TABLE financial_statements(
    id INTEGER PRIMARY KEY,
    market TEXT,
    ticker TEXT,
    period_end TEXT,
    period_type TEXT,
    fiscal_year INTEGER,
    fiscal_quarter INTEGER,
    currency TEXT,
    revenue REAL,
    ebitda REAL,
    ebit REAL,
    net_income REAL,
    eps REAL,
    operating_cash_flow REAL,
    free_cash_flow REAL,
    total_assets REAL,
    total_liabilities REAL,
    equity REAL,
    current_assets REAL,
    current_liabilities REAL,
    total_debt REAL,
    cash_and_cash_equivalents REAL,
    pretax_income REAL,
    tax_expense REAL
);
CREATE TABLE fundamentals(
    id INTEGER PRIMARY KEY,
    market TEXT,
    ticker TEXT,
    market_cap REAL,
    updated_at TEXT
);
"""


class FinancialHealthFoundationRC170h1Tests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.executescript(SCHEMA)

    def tearDown(self):
        self.c.close()

    def add_statement(self, ident, year, *, fiscal_year=True):
        self.c.execute(
            """
            INSERT INTO financial_statements(
                id,market,ticker,period_end,period_type,fiscal_year,currency,
                revenue,ebit,net_income,operating_cash_flow,total_assets,
                total_liabilities,equity,current_assets,current_liabilities,total_debt
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                ident, "GPW", "AAA", f"{year}-12-31", "ANNUAL",
                year if fiscal_year else None, "PLN",
                1000 + ident * 100, 100, 80, 90, 1000,
                400, 600, 300, 150, 200,
            ),
        )

    def test_pair_prefers_previous_fiscal_year(self):
        self.add_statement(1, 2023)
        self.add_statement(2, 2024)
        self.add_statement(3, 2025)
        pair = load_statement_pair(self.c, market="gpw", ticker="aaa")
        self.assertEqual(pair["current"]["fiscal_year"], 2025)
        self.assertEqual(pair["previous"]["fiscal_year"], 2024)

    def test_pair_falls_back_chronologically_without_fiscal_year(self):
        self.add_statement(1, 2024, fiscal_year=False)
        self.add_statement(2, 2025, fiscal_year=False)
        pair = load_statement_pair(self.c, market="GPW", ticker="AAA")
        self.assertEqual(pair["current"]["period_end"], "2025-12-31")
        self.assertEqual(pair["previous"]["period_end"], "2024-12-31")
        self.assertTrue(pair["warnings"])

    def test_context_reports_missing_inputs_without_inventing_values(self):
        self.add_statement(1, 2024)
        self.add_statement(2, 2025)
        self.c.execute(
            "INSERT INTO fundamentals VALUES(1,'GPW','AAA',1000000,'2026-01-01')"
        )
        context = financial_health_context(self.c, market="GPW", ticker="AAA")

        self.assertEqual(context["current_fiscal_year"], 2025)
        self.assertEqual(context["previous_fiscal_year"], 2024)
        self.assertIn("PIOTROSKI", context["model_readiness"])
        self.assertIn("ALTMAN", context["model_readiness"])
        self.assertIn("BENEISH", context["model_readiness"])

        piotroski = context["model_readiness"]["PIOTROSKI"]
        altman = context["model_readiness"]["ALTMAN"]
        beneish = context["model_readiness"]["BENEISH"]

        self.assertFalse(piotroski["ready"])
        self.assertIn("gross_profit", piotroski["missing_current"])
        self.assertNotIn("shares_outstanding", piotroski["missing_external"])
        self.assertEqual(piotroski["missing_external"], [])

        self.assertFalse(altman["ready"])
        self.assertIn("retained_earnings", altman["missing_current"])
        self.assertNotIn("market_cap", altman["missing_external"])

        self.assertFalse(beneish["ready"])
        self.assertIn("accounts_receivable", beneish["missing_current"])
        self.assertGreater(beneish["coverage_pct"], 0)
        self.assertLess(beneish["coverage_pct"], 100)

    def test_missing_table_is_clear_error(self):
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(ValueError, "financial_statements"):
                load_statement_pair(other, market="GPW", ticker="AAA")
        finally:
            other.close()

    def test_missing_annual_report_is_clear_error(self):
        with self.assertRaisesRegex(ValueError, "Brak rocznych"):
            load_statement_pair(self.c, market="GPW", ticker="AAA")


if __name__ == "__main__":
    unittest.main()
