import inspect
import unittest

from app.api.internal import InwestorAPI


class RC170aRegressionCompatibilityTests(unittest.TestCase):
    def test_financial_statements_methods_are_investor_api_methods(self):
        self.assertTrue(hasattr(InwestorAPI, "financial_statements_status"))
        self.assertTrue(hasattr(InwestorAPI, "financial_statements_list"))

    def test_existing_api_methods_remain_available(self):
        for name in (
            "market_data_status",
            "watchlist_update_levels",
            "transaction_list",
            "dashboard_snapshot",
            "close",
        ):
            with self.subTest(name=name):
                self.assertTrue(
                    hasattr(InwestorAPI, name),
                    f"InwestorAPI lost existing method: {name}",
                )
                self.assertTrue(inspect.isfunction(getattr(InwestorAPI, name)))


if __name__ == "__main__":
    unittest.main()
