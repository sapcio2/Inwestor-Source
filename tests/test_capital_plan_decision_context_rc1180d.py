from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_loads_read_only_decision_center(self):
        js=Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn('cpRequest("/api/v1/portfolio/capital-plan")',js)
        self.assertIn('cpRequest("/api/v1/decision-center")',js)
        self.assertIn("Promise.allSettled",js)
        for x in ('method:"POST"','method: "POST"','method:"PUT"','method:"DELETE"'): self.assertNotIn(x,js)
    def test_decision_failure_does_not_block_plan(self):
        js=Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn('planResult.status!=="fulfilled"',js)
        self.assertIn('decisionResult.status==="fulfilled"',js)
        self.assertIn("Kontekst Decision Center jest niedostępny",js)
    def test_does_not_recalculate_allocation_or_decision(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn("item.planned_amount_pln", js)
        self.assertIn("item.max_add_capacity_pln", js)

        for token in (
            "planned_amount_pln =",
            "max_add_capacity_pln =",
            "priority_action =",
            "decision.recommendation =",
            'decision["recommendation"] =',
            "decision['recommendation'] =",
        ):
            self.assertNotIn(token, js)


    def test_uses_existing_decision_fields(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn("decision?.recommendation", js)
        self.assertIn("decision.confidence", js)
        self.assertNotIn("cpPortfolioPolicy(", js)
        self.assertNotIn("item?.portfolio_action", js)
        self.assertNotIn("item?.portfolio_constraint", js)


    def test_ui_columns(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        for token in (
            ">Decyzja</th>",
            ">Pewność</th>",
            'id="capital-plan-decision-notice"',
        ):
            self.assertIn(token, html)
        self.assertNotIn(">Portfel</th>", html)

