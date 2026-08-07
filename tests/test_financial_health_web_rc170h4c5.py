from pathlib import Path
import unittest


class FinancialHealthWebRC170h4c5Tests(unittest.TestCase):
    def test_frontend_contract(self):
        html=Path("app/frontend/index.html").read_text()
        api=Path("app/frontend/api.js").read_text()
        app=Path("app/frontend/app.js").read_text()
        module=Path("app/frontend/financial_health.js").read_text()
        css=Path("app/frontend/styles.css").read_text()

        for token in (
            "Financial Health Score",
            'id="financial-health-form"',
            'id="financial-health-score"',
            'id="financial-health-rating"',
            'id="financial-health-confidence"',
            'id="financial-health-flags"',
            'id="financial-health-drivers-body"',
        ):
            self.assertIn(token,html)

        self.assertIn("/api/v1/market-intelligence/financial-health/",api)
        self.assertIn("getFinancialHealth",api)
        self.assertIn("FinancialHealthView",app)
        self.assertIn("./financial_health.js",app)
        self.assertIn("financial_health.js",app)
        self.assertIn("class FinancialHealthView",module)
        self.assertIn("risk_flags",module)
        self.assertIn("weighted_contribution",module)
        self.assertIn("financial-health-kpi-grid",css)

    def test_existing_frontend_version_is_preserved(self):
        app=Path("app/frontend/app.js").read_text()
        html=Path("app/frontend/index.html").read_text()
        self.assertIn('version: "RC1.7.0g"',app)
        self.assertIn("RC1.7.0g",html)


if __name__=="__main__":
    unittest.main()
