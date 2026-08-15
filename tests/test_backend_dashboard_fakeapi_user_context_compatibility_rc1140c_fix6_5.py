from pathlib import Path
import ast
import unittest

class BackendDashboardFakeAPIUserContextCompatibilityRC1140cFix65Tests(unittest.TestCase):
    def test_fake_dashboard_api_accepts_user_id(self):
        tree = ast.parse(Path("tests/test_backend_dashboard.py").read_text(encoding="utf-8"))
        found = False
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == "_FakeDashboardAPI":
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == "dashboard_snapshot":
                        names = [arg.arg for arg in item.args.args + item.args.kwonlyargs]
                        self.assertIn("user_id", names)
                        found = True
        self.assertTrue(found, "Nie znaleziono _FakeDashboardAPI.dashboard_snapshot")

if __name__ == "__main__":
    unittest.main()
