from pathlib import Path
import unittest


class PortfolioFinancialHealthContractRC170h4c6Tests(unittest.TestCase):
    def test_backend_contract(self):
        routes=Path("app/backend/routes/portfolio.py").read_text()
        schemas=Path("app/backend/schemas.py").read_text()
        internal=Path("app/api/internal.py").read_text()
        engine=Path("app/backend/portfolio_financial_health.py").read_text()

        self.assertIn('"/portfolio/financial-health"',routes)
        self.assertIn('operation_id="portfolio.financial_health"',routes)
        self.assertIn("PortfolioFinancialHealthResponse",schemas)
        self.assertIn("def portfolio_financial_health",internal)
        self.assertIn("weighted_average_score",engine)
        self.assertIn("top_risk_flags",engine)

    def test_frontend_contract(self):
        html=Path("app/frontend/index.html").read_text()
        api=Path("app/frontend/api.js").read_text()
        app=Path("app/frontend/app.js").read_text()
        module=Path("app/frontend/portfolio_financial_health.js").read_text()

        self.assertIn("Portfolio Financial Health",html)
        self.assertIn("portfolio-health-ranking-body",html)
        self.assertIn("portfolio-health-risk-flags",html)
        self.assertIn("/api/v1/portfolio/financial-health",api)
        self.assertIn("getPortfolioFinancialHealth",api)
        self.assertIn("PortfolioFinancialHealthView",app)
        self.assertIn("class PortfolioFinancialHealthView",module)


if __name__=="__main__":
    unittest.main()
