from pathlib import Path
import unittest


class PortfolioFinancialHealthWebRC170h4c6Tests(unittest.TestCase):
    def test_portfolio_dashboard_contains_health_widgets(self):
        html=Path("app/frontend/index.html").read_text()
        css=Path("app/frontend/styles.css").read_text()
        for token in (
            "portfolio-health-average",
            "portfolio-health-coverage",
            "portfolio-health-distribution",
            "portfolio-health-ranking-body",
            "portfolio-health-risk-flags",
        ):
            self.assertIn(token,html)
        self.assertIn("portfolio-health-kpis",css)
        self.assertIn("portfolio-health-layout",css)

    def test_frontend_module_escapes_backend_text(self):
        module=Path("app/frontend/portfolio_financial_health.js").read_text()
        self.assertIn("escapeHtml",module)
        self.assertIn("replaceAll",module)


if __name__=="__main__":
    unittest.main()
