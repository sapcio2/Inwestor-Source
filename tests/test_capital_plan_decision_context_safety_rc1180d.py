from pathlib import Path
import unittest
from app.backend.application import create_app
class T(unittest.TestCase):
    def test_endpoints_exist(self):
        paths=create_app(initialize_runtime=False).openapi()["paths"]
        self.assertIn("/api/v1/portfolio/capital-plan",paths); self.assertIn("/api/v1/decision-center",paths)
        self.assertIn("get",paths["/api/v1/portfolio/capital-plan"]); self.assertIn("get",paths["/api/v1/decision-center"])
    def test_no_mutating_calls(self):
        js=Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        for x in ("recordCompositeDecisionRecheck","placeOrder","executeOrder","refreshMarketData","refreshFundamental"): self.assertNotIn(x,js)
    def test_capital_plan_backend_semantics_unchanged(self):
        s=Path("app/services/web_capital_plan.py").read_text(encoding="utf-8")
        for x in ('"read_only": True','"creates_orders": False','"changes_decisions": False','"allocation_mode": "CAPACITY_ONLY"'): self.assertIn(x,s)
if __name__=="__main__": unittest.main()
