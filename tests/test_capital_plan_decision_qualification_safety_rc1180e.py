from pathlib import Path
import unittest

class CapitalPlanDecisionQualificationSafetyRC1180eTests(unittest.TestCase):
    def test_frontend_remains_read_only(self):
        js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.assertIn('cpRequest("/api/v1/portfolio/capital-plan")', js)
        self.assertIn('cpRequest("/api/v1/decision-center")', js)
        for forbidden in (
            'method:"POST"', 'method: "POST"', 'method:"PUT"', 'method:"DELETE"',
            "recordCompositeDecisionRecheck", "placeOrder", "executeOrder",
        ):
            self.assertNotIn(forbidden, js)

    def test_backend_semantics_untouched(self):
        service = Path("app/services/web_capital_plan.py").read_text(encoding="utf-8")
        for token in (
            '"read_only": True',
            '"informational_only": True',
            '"creates_orders": False',
            '"changes_decisions": False',
            '"allocation_mode": "CAPACITY_ONLY"',
        ):
            self.assertIn(token, service)

    def test_old_unknown_portfolio_column_does_not_return(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertNotIn(">Portfel</th>", html)

if __name__ == "__main__":
    unittest.main()
