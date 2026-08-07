import unittest

from app.api.internal import InwestorAPI


class FinancialGrowthAPIRegressionRC170eTests(unittest.TestCase):
    def test_growth_and_existing_methods_remain_on_api(self):
        for name in (
            "financial_growth_summary",
            "financial_growth_history",
            "financial_growth_universe",
            "financial_ratios_latest",
            "financial_statements_import_one",
            "financial_statements_list",
            "market_data_status",
            "watchlist_update_levels",
            "transaction_list",
            "dashboard_snapshot",
            "close",
        ):
            with self.subTest(name=name):
                self.assertTrue(hasattr(InwestorAPI, name), name)


if __name__ == "__main__":
    unittest.main()
