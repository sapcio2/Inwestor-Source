import unittest

from app.api.internal import InwestorAPI


class DCFAPIRegressionRC170fTests(unittest.TestCase):
    def test_dcf_and_existing_api_methods_remain_available(self):
        for name in (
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
