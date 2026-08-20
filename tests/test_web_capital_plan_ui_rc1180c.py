from pathlib import Path
import unittest
class WebCapitalPlanUIRC1180cTests(unittest.TestCase):
    def test_index_exposes_capital_plan_subview(self):
        html=Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('data-portfolio-subview="capital-plan"',html);self.assertIn('id="portfolio-capital-plan-panel"',html);self.assertIn('id="capital-plan-positions-body"',html);self.assertIn("Alokacja techniczna",html);self.assertIn("To nie jest rekomendacja zakupu.",html)
    def test_frontend_calls_read_only_endpoint(self):
        source=Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn('"/api/v1/portfolio/capital-plan"',source);self.assertNotIn('method: "POST"',source);self.assertNotIn('method: "PUT"',source);self.assertNotIn('method: "DELETE"',source)
    def test_ui_does_not_call_orders_or_decision_center(self):
        source=Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertNotIn("/orders",source);self.assertNotIn("createOrder",source);self.assertIn('cpRequest("/api/v1/decision-center")',source);self.assertNotIn('method:"POST"',source);self.assertNotIn('method: "POST"',source);self.assertNotIn("recordCompositeDecisionRecheck",source);self.assertIn("planned_amount_pln",source);self.assertIn("max_add_capacity_pln",source)
    def test_controller_loads_capital_plan_lazily(self):
        source=Path("app/frontend/portfolio_performance.js").read_text(encoding="utf-8")
        self.assertIn('target === "capital-plan"',source);self.assertIn('import("./capital_plan.js")',source);self.assertIn("loadCapitalPlan()",source)
    def test_styles_expose_layout(self):
        css=Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn("/* RC1.18.0c — Web Capital Plan UI */",css);self.assertIn(".capital-plan-metrics-grid",css);self.assertIn(".capital-plan-status--negative",css)
if __name__=="__main__": unittest.main()
