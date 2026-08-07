import sqlite3
import unittest

from app.backend.financial_growth import growth_summary
from app.backend.financial_statements import save_financial_statement
from app.database.migrations import migrate


class FinancialGrowthQuarterlyRC170eTests(unittest.TestCase):
    def test_quarterly_yoy_uses_same_fiscal_quarter_prior_year(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        try:
            migrate(c)
            for year, revenue in ((2025, 100.0), (2026, 125.0)):
                save_financial_statement(
                    c,
                    market="USA", ticker="AAA",
                    period_end=f"{year}-03-31",
                    period_type="QUARTERLY",
                    fiscal_year=year, fiscal_quarter=1,
                    currency="USD", revenue=revenue,
                )
            summary = growth_summary(c, market="USA", ticker="AAA", period_type="QUARTERLY")
            revenue = next(item for item in summary["metrics"] if item["metric"] == "revenue")
            self.assertAlmostEqual(revenue["yoy_pct"], 25.0)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
