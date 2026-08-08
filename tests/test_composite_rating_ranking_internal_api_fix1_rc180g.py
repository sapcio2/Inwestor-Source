import ast
from pathlib import Path
import unittest

from app.api.internal import InwestorAPI


class CompositeRatingRankingInternalApiFix1RC180gTests(unittest.TestCase):
    def test_existing_and_new_methods_are_direct_class_members(self):
        required = {
            "financial_growth_summary",
            "financial_ratios_latest",
            "financial_statements_import_one",
            "financial_statements_list",
            "market_data_status",
            "watchlist_update_levels",
            "transaction_list",
            "dashboard_snapshot",
            "close",
            "composite_rating_ranking",
        }
        module = ast.parse(Path("app/api/internal.py").read_text())
        cls = next(
            node for node in module.body
            if isinstance(node, ast.ClassDef) and node.name == "InwestorAPI"
        )
        names = {
            node.name for node in cls.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.assertTrue(required.issubset(names), required - names)

    def test_methods_exist_on_runtime_class(self):
        for name in (
            "dashboard_snapshot",
            "transaction_list",
            "financial_statements_list",
            "market_data_status",
            "watchlist_update_levels",
            "close",
            "composite_rating_ranking",
        ):
            with self.subTest(name=name):
                self.assertTrue(hasattr(InwestorAPI, name), name)


if __name__ == "__main__":
    unittest.main()
