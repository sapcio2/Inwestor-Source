from pathlib import Path
import unittest


class CapitalPlanFinalBaselineFix6RC1180dTests(unittest.TestCase):
    def test_rc1180d_test_file_compiles_and_matches_final_contract(self):
        path = Path("tests/test_capital_plan_decision_context_rc1180d.py")
        source = path.read_text(encoding="utf-8")

        compile(source, str(path), "exec")

        self.assertIn('self.assertNotIn(">Portfel</th>", html)', source)
        self.assertIn('self.assertNotIn("cpPortfolioPolicy(", js)', source)
        self.assertIn('self.assertNotIn("item?.portfolio_action", js)', source)
        self.assertIn('self.assertNotIn("item?.portfolio_constraint", js)', source)

    def test_final_frontend_contract(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")

        pos = html.find('id="capital-plan-positions-body"')
        self.assertGreaterEqual(pos, 0)
        block = html[max(0, pos - 1200):pos + 1200]

        self.assertIn(">Decyzja</th>", block)
        self.assertIn(">Pewność</th>", block)
        self.assertNotIn(">Portfel</th>", block)
        self.assertIn('colspan="11"', block)

        self.assertIn('cpRequest("/api/v1/decision-center")', js)
        self.assertIn("decision?.recommendation", js)
        self.assertIn("decision.confidence", js)

        for token in (
            "function cpPortfolioPolicy",
            "cpPortfolioPolicy(decision)",
            "item?.portfolio_action",
            "item?.portfolio_constraint",
            'method:"POST"',
            'method: "POST"',
            "recordCompositeDecisionRecheck",
            "placeOrder",
            "executeOrder",
        ):
            self.assertNotIn(token, js)


if __name__ == "__main__":
    unittest.main()
