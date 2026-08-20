from pathlib import Path
import unittest


class CapitalPlanRemoveUnknownPortfolioFix3RC1180dTests(unittest.TestCase):
    def test_final_table_has_decision_confidence_without_portfolio_column(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn(">Decyzja</th>", html)
        self.assertIn(">Pewność</th>", html)

        marker = 'id="capital-plan-positions-body"'
        pos = html.find(marker)
        self.assertGreaterEqual(pos, 0)
        block = html[max(0, pos - 1200):pos + 1200]

        self.assertNotIn(">Portfel</th>", block)
        self.assertIn('colspan="10"', block)

    def test_js_no_longer_uses_portfolio_policy(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        for token in (
            "function cpPortfolioPolicy",
            "cpPortfolioPolicy(decision)",
            "item?.portfolio_action",
            "item?.portfolio_constraint",
            "cpDecisionClass(policy)",
            "cpEscape(policy",
        ):
            self.assertNotIn(token, js)

    def test_decision_and_confidence_remain(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn('cpRequest("/api/v1/decision-center")', js)
        self.assertIn("decision?.recommendation", js)
        self.assertIn("decision.confidence", js)
        self.assertIn(
            "Decyzja i pewność pochodzą z istniejącego Decision Center.",
            js,
        )

    def test_read_only_contract_remains(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        for token in (
            'method:"POST"',
            'method: "POST"',
            "recordCompositeDecisionRecheck",
            "placeOrder",
            "executeOrder",
        ):
            self.assertNotIn(token, js)


if __name__ == "__main__":
    unittest.main()
