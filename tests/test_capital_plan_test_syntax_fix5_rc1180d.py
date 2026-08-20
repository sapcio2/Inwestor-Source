from pathlib import Path
import unittest


class CapitalPlanTestSyntaxFix5RC1180dTests(unittest.TestCase):
    def test_rc1180d_test_file_compiles(self):
        path = Path("tests/test_capital_plan_decision_context_rc1180d.py")
        source = path.read_text(encoding="utf-8")
        compile(source, str(path), "exec")

    def test_final_baseline_assertions_are_present(self):
        source = Path("tests/test_capital_plan_decision_context_rc1180d.py").read_text(encoding="utf-8")
        self.assertIn('self.assertNotIn("cpPortfolioPolicy(", js)', source)
        self.assertIn('self.assertNotIn("item?.portfolio_action", js)', source)
        self.assertIn('self.assertNotIn("item?.portfolio_constraint", js)', source)
        self.assertIn('self.assertNotIn(">Portfel</th>", html)', source)


if __name__ == "__main__":
    unittest.main()
