import ast
from pathlib import Path
import unittest

from app.api.internal import InwestorAPI
from app.backend.application import create_app


class FinancialStatementsImportRegressionRC170bFix1Tests(unittest.TestCase):
    def test_investor_api_keeps_existing_and_new_methods(self):
        required = (
            "financial_statements_status",
            "financial_statements_list",
            "financial_statements_import_status",
            "financial_statements_sync_history",
            "financial_statements_import_one",
            "financial_statements_import_universe",
            "market_data_status",
            "watchlist_update_levels",
            "transaction_list",
            "dashboard_snapshot",
            "close",
        )
        for name in required:
            with self.subTest(name=name):
                self.assertTrue(hasattr(InwestorAPI, name), name)

    def test_methods_are_direct_class_members_not_nested_functions(self):
        tree = ast.parse(Path("app/api/internal.py").read_text())
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "InwestorAPI")
        names = {node.name for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for name in (
            "financial_statements_list",
            "market_data_status",
            "watchlist_update_levels",
            "transaction_list",
            "dashboard_snapshot",
            "close",
        ):
            self.assertIn(name, names)

    def test_new_import_operations_have_descriptions(self):
        app = create_app()
        schema = app.openapi()
        expected = (
            ("/api/v1/market-intelligence/financial-statements/import/status", "get"),
            ("/api/v1/market-intelligence/financial-statements/import/history", "get"),
            ("/api/v1/market-intelligence/financial-statements/import/{market}/{ticker}", "post"),
            ("/api/v1/market-intelligence/financial-statements/import-universe", "post"),
        )
        for path, method in expected:
            with self.subTest(path=path, method=method):
                operation = schema["paths"][path][method]
                self.assertTrue(operation.get("summary"))
                self.assertTrue(operation.get("description"))


if __name__ == "__main__":
    unittest.main()
