import ast
from pathlib import Path
import unittest
from app.api.internal import InwestorAPI

class T(unittest.TestCase):
    def test_method_is_direct_member(self):
        module = ast.parse(Path("app/api/internal.py").read_text())
        cls = next(x for x in module.body if isinstance(x, ast.ClassDef) and x.name == "InwestorAPI")
        names = {x.name for x in cls.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.assertIn("financial_statements_import_coverage", names)
        self.assertTrue(hasattr(InwestorAPI, "financial_statements_import_coverage"))
        self.assertIn("composite_rating_ranking", names)
        self.assertIn("composite_rating_decision_details", names)
