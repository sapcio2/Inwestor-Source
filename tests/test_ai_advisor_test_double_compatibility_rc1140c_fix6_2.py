import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class AIAdvisorTestDoubleCompatibilityRC1140cFix62Tests(unittest.TestCase):
    def test_ai_advisor_test_doubles_accept_route_user_context(self):
        for rel in (
            "tests/test_backend_ai_advisor.py",
            "tests/test_backend_ai_advisor_schema_regression.py",
        ):
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
            funcs = [
                n for n in ast.walk(tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                and n.name == "dashboard_snapshot"
            ]
            self.assertTrue(funcs, rel)
            for fn in funcs:
                names = {a.arg for a in fn.args.args + fn.args.kwonlyargs}
                self.assertTrue(
                    "user_id" in names or fn.args.kwarg is not None,
                    f"{rel}:{fn.lineno} dashboard_snapshot nie akceptuje user_id/**kwargs",
                )

if __name__ == "__main__":
    unittest.main()
