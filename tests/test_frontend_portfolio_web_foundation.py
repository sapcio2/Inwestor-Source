from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "app" / "frontend"


class PortfolioWebFoundationTests(unittest.TestCase):
    def test_frontend_version_is_updated(self):
        app_js = (FRONTEND / "app.js").read_text(encoding="utf-8")
        self.assertIn('version: "RC1.6.0d.1"', app_js)

    def test_portfolio_module_renders_insights_and_allocation(self):
        source = (FRONTEND / "portfolio.js").read_text(encoding="utf-8")
        for marker in (
            "portfolio-largest-position",
            "portfolio-top3-weight",
            "portfolio-best-position",
            "portfolio-quotes-freshness",
            "portfolio-account-allocation",
            "portfolio-currency-allocation",
        ):
            self.assertIn(marker, source)

    def test_portfolio_view_contains_foundation_sections(self):
        html = (FRONTEND / "index.html").read_text(encoding="utf-8")
        for marker in (
            "RC1.4.0a",
            "Największa pozycja",
            "Top 3 koncentracja",
            "Najlepsza pozycja",
            "Aktualność notowań",
            "portfolio-account-allocation",
            "portfolio-currency-allocation",
        ):
            self.assertIn(marker, html)

    def test_styles_include_responsive_foundation(self):
        css = (FRONTEND / "styles.css").read_text(encoding="utf-8")
        self.assertIn("portfolio-insight-grid", css)
        self.assertIn("portfolio-insight-card", css)
        self.assertIn("@media", css)


if __name__ == "__main__":
    unittest.main()
