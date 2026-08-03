from pathlib import Path
import unittest


class FrontendAIAdvisorContractTests(unittest.TestCase):
    def setUp(self):
        self.index = Path("app/frontend/index.html").read_text(
            encoding="utf-8"
        )
        self.app = Path("app/frontend/app.js").read_text(
            encoding="utf-8"
        )
        self.api = Path("app/frontend/api.js").read_text(
            encoding="utf-8"
        )
        self.advisor = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")
        self.styles = Path(
            "app/frontend/styles.css"
        ).read_text(encoding="utf-8")

    def test_separate_ai_advisor_view_is_present(self):
        for marker in (
            'data-view-target="ai-advisor-view"',
            'id="ai-advisor-view"',
            'id="ai-advisor-headline"',
            'id="ai-advisor-focus-grid"',
            'id="ai-advisor-recommendations"',
            'id="ai-advisor-health"',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.index)

    def test_api_client_uses_dedicated_endpoint(self):
        self.assertIn(
            'requestJson(`/api/v1/ai-advisor${query}`)',
            self.api,
        )
        self.assertIn("getAIAdvisor", self.app)
        self.assertIn(
            '["aiAdvisor", getAIAdvisor()]',
            self.app,
        )

    def test_ai_advisor_view_renders_core_contract(self):
        for marker in (
            "class AIAdvisorView",
            "primary_decision",
            "best_opportunity",
            "largest_risk",
            "recommendations",
            "portfolio_health",
            "blocking_issue",
            "expected_impact",
            "affected_ticker",
            'kind === "strategy" ? "Pierwszy krok"',
            'data-advisor-kind="${kind}"',
            "Dlaczego teraz?",
            "Co odblokuje decyzję?",
            "Co dalej?",
            "ai-advisor-explanation",
            "MARKET",
            "ai-advisor-row-market",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.advisor)

    def test_ai_advisor_styles_are_present(self):
        for selector in (
            ".ai-advisor-hero",
            ".ai-advisor-focus-grid",
            ".ai-advisor-focus-card",
            ".ai-advisor-recommendation-row",
            ".ai-advisor-health",
            ".ai-advisor-blocker",
            ".ai-advisor-explanation",
            ".ai-advisor-row-market",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.styles)


if __name__ == "__main__":
    unittest.main()
