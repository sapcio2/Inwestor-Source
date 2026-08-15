from pathlib import Path
import ast
import unittest

class AttentionRouteFakeAPIUserContextCompatibilityRC1140cFix64Tests(unittest.TestCase):
    def test_fake_api_dashboard_snapshot_accepts_user_id(self):
        tree = ast.parse(Path("tests/test_attention_route_rc1120a.py").read_text(encoding="utf-8"))
        found = False
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == "FakeAPI":
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == "dashboard_snapshot":
                        names = [arg.arg for arg in item.args.args + item.args.kwonlyargs]
                        self.assertIn("user_id", names)
                        found = True
        self.assertTrue(found, "Nie znaleziono FakeAPI.dashboard_snapshot")

if __name__ == "__main__":
    unittest.main()
