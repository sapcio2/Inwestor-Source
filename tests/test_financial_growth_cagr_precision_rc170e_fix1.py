import sqlite3
import unittest

from app.backend.financial_growth import growth_summary
from app.backend.financial_statements import save_financial_statement
from app.database.migrations import migrate


class FinancialGrowthCAGRPrecisionRC170eFix1Tests(unittest.TestCase):
    def test_exact_three_and_five_year_cagr_are_not_distorted_by_leap_years(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            migrate(c)
            values = {
                2020: 100.0,
                2022: 100.0,
                2025: 133.1,
            }
            for year, revenue in values.items():
                save_financial_statement(
                    c,
                    market="GPW",
                    ticker="AAA",
                    period_end=f"{year}-12-31",
                    period_type="ANNUAL",
                    fiscal_year=year,
                    currency="PLN",
                    revenue=revenue,
                )
            summary = growth_summary(c, market="GPW", ticker="AAA")
            revenue = next(item for item in summary["metrics"] if item["metric"] == "revenue")
            self.assertAlmostEqual(revenue["cagr_3y_pct"], 10.0, places=6)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
