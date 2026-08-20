from pathlib import Path
import unittest
from app.backend.application import create_app
class WebCapitalPlanUIContractRC1180cTests(unittest.TestCase):
    def test_backend_endpoint_remains_available(self):
        paths=create_app(initialize_runtime=False).openapi()["paths"]; self.assertIn("/api/v1/portfolio/capital-plan",paths); self.assertIn("get",paths["/api/v1/portfolio/capital-plan"]); self.assertNotIn("post",paths["/api/v1/portfolio/capital-plan"])
    def test_notice_contract_remains_explicit(self):
        source=Path("app/services/web_capital_plan.py").read_text(encoding="utf-8"); self.assertIn('"read_only": True',source); self.assertIn('"creates_orders": False',source); self.assertIn('"changes_decisions": False',source); self.assertIn('"allocation_mode": "CAPACITY_ONLY"',source)
    def test_capital_plan_module_is_separate_from_simulator(self):
        source=Path("app/frontend/portfolio_performance.js").read_text(encoding="utf-8"); self.assertIn('import("./capital_plan.js")',source); self.assertIn('import("./portfolio_simulator.js")',source)
if __name__=="__main__": unittest.main()
