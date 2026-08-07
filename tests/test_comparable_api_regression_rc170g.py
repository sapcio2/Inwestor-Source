import unittest

from app.api.internal import InwestorAPI


class ComparableAPIRegressionRC170gTests(unittest.TestCase):
    def test_new_and_existing_methods_remain_on_api(self):
        for name in (
            "comparable_valuation",
            "dcf_valuation",
            "fair_value_proposals",
            "financial_growth_summary",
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
