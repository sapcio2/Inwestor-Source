import unittest
from app.api.internal import InwestorAPI
class FinancialRatiosAPIRegressionRC170dTests(unittest.TestCase):
    def test_methods_remain_class_members(self):
        for name in ('financial_ratios_latest','financial_ratios_history','financial_ratios_universe','financial_statements_import_one','financial_statements_list','market_data_status','watchlist_update_levels','transaction_list','dashboard_snapshot','close'):
            with self.subTest(name=name): self.assertTrue(hasattr(InwestorAPI,name),name)
if __name__ == '__main__': unittest.main()
