import sqlite3
import unittest

from app.backend.fair_value import create_proposal


class DCFFairValueIntegrationRC170fTests(unittest.TestCase):
    def test_dcf_is_added_as_fair_value_model_when_data_are_available(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            c.executescript("""
                CREATE TABLE fundamentals(
                    id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, currency TEXT,
                    pe REAL, pb REAL, ev_ebitda REAL, earnings_growth REAL, roe REAL,
                    free_cash_flow REAL, market_cap REAL, updated_at TEXT
                );
                CREATE TABLE quotes(ticker TEXT, price REAL);
                CREATE TABLE financial_statements(
                    id INTEGER PRIMARY KEY, market TEXT, ticker TEXT, period_end TEXT,
                    period_type TEXT, fiscal_year INTEGER, fiscal_quarter INTEGER,
                    currency TEXT, revenue REAL, ebitda REAL, ebit REAL, net_income REAL,
                    eps REAL, free_cash_flow REAL, total_debt REAL,
                    cash_and_cash_equivalents REAL
                );
            """)
            c.execute("INSERT INTO fundamentals VALUES(1,'GPW','AAA','PLN',10,1,7,10,15,100,1000,'2026-01-01')")
            c.execute("INSERT INTO quotes VALUES('AAA',10)")
            c.execute("INSERT INTO financial_statements VALUES(1,'GPW','AAA','2025-12-31','ANNUAL',2025,NULL,'PLN',1000,200,150,100,2,100,200,50)")
            c.commit()
            proposal = create_proposal(c, market="GPW", ticker="AAA")
            models = {model["model"] for model in proposal["models"]}
            self.assertIn("DCF", models)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
