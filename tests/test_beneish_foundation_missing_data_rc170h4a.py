import sqlite3
import unittest

from app.backend.beneish_foundation import beneish_components


class BeneishFoundationMissingDataRC170h4aTests(unittest.TestCase):
    def test_current_project_schema_is_supported_without_guessing_missing_fields(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE financial_statements(
                    id INTEGER PRIMARY KEY,
                    market TEXT,
                    ticker TEXT,
                    period_end TEXT,
                    period_type TEXT,
                    fiscal_year INTEGER,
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
            """)
            for ident, year, revenue in ((1, 2024, 1000), (2, 2025, 1100)):
                c.execute(
                    """
                    INSERT INTO financial_statements(
                        id,market,ticker,period_end,period_type,fiscal_year,currency,
                        revenue,operating_cash_flow,total_assets,total_liabilities,
                        current_assets,current_liabilities,total_debt
                    ) VALUES(?, 'GPW','AAA',?,'ANNUAL',?,'PLN',?,90,1000,400,300,150,200)
                    """,
                    (ident, f"{year}-12-31", year, revenue),
                )
            c.commit()

            result = beneish_components(c, market="GPW", ticker="AAA")
            values = {item["code"]: item for item in result["components"]}

            self.assertFalse(result["complete"])
            self.assertTrue(values["SGI"]["available"])
            self.assertTrue(values["LVGI"]["available"])
            for code in ("DSRI", "GMI", "AQI", "DEPI", "SGAI", "TATA"):
                self.assertFalse(values[code]["available"])
            self.assertTrue(any("nie są estymowane" in w for w in result["warnings"]))
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
