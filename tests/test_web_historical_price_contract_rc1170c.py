from pathlib import Path
import unittest
from app.backend.application import create_app

class WebHistoricalPriceContractRC1170cTests(unittest.TestCase):
    def test_openapi_exposes_history_read_and_sync(self):
        paths=create_app().openapi()["paths"]
        self.assertIn("/api/v1/portfolio/history/{ticker}",paths)
        self.assertIn("get",paths["/api/v1/portfolio/history/{ticker}"])
        self.assertIn("/api/v1/portfolio/history/{ticker}/sync",paths)
        self.assertIn("post",paths["/api/v1/portfolio/history/{ticker}/sync"])

    def test_benchmark_chart_has_named_series_colors(self):
        js=Path("app/frontend/portfolio_performance.js").read_text(encoding="utf-8")
        css=Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn('data-series="${perfEscape(name)}"',js)
        for name in ("Portfel","WIG","WIG20","mWIG40","sWIG80","S&P 500"):
            self.assertIn(f'data-series="{name}"',css)

if __name__=="__main__":
    unittest.main()
