from pathlib import Path
import unittest

from app.backend.application import create_app


class WebCapitalPlanContractRC1180aTests(unittest.TestCase):
    def test_route_is_exposed_and_user_scoped(self):
        source = Path("app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        self.assertIn('"/portfolio/capital-plan"', source)
        self.assertIn('operation_id="portfolio.capital_plan"', source)
        start = source.index("def portfolio_capital_plan(")
        end = source.find("\n@router.", start)
        block = source[start:] if end < 0 else source[start:end]
        self.assertIn('user_id=int(identity.user["id"])', block)

    def test_internal_api_uses_private_portfolio_summary(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index("def portfolio_capital_plan(")
        end = source.index("def portfolio_summary(", start)
        block = source[start:end]
        self.assertIn("self.portfolio_summary(user_id=int(user_id))", block)
        self.assertIn("build_web_capital_plan(", block)

    def test_service_is_read_only(self):
        source = Path("app/services/web_capital_plan.py").read_text(encoding="utf-8")
        self.assertNotIn("save_capital_plan(", source)
        self.assertNotIn("connection.commit(", source)
        self.assertIn('"creates_orders": False', source)
        self.assertIn('"changes_decisions": False', source)

    def test_openapi_contains_capital_plan(self):
        paths = create_app(initialize_runtime=False).openapi()["paths"]
        self.assertIn("/api/v1/portfolio/capital-plan", paths)
        self.assertIn("get", paths["/api/v1/portfolio/capital-plan"])


if __name__ == "__main__":
    unittest.main()
