from pathlib import Path
import unittest


class ProgressiveDashboardLoadingRC1170cFix3Tests(unittest.TestCase):
    def setUp(self):
        self.source = Path("app/frontend/app.js").read_text(encoding="utf-8")

    def test_dashboard_no_longer_waits_for_all_results_before_state_update(self):
        self.assertNotIn("const results = await Promise.allSettled(", self.source)
        self.assertIn("state[name] = value;", self.source)

    def test_each_success_renders_immediately(self):
        self.assertIn("state[name] = value;", self.source)

        assignment_index = self.source.index("state[name] = value;")
        render_index = self.source.index("render();", assignment_index)

        self.assertGreater(render_index, assignment_index)

    def test_each_request_is_wrapped_for_progressive_settlement(self):
        self.assertIn(
            "const settledPromises = requests.map(([name, promise]) =>",
            self.source,
        )
        self.assertIn(
            "const progressiveResults = await Promise.all(settledPromises);",
            self.source,
        )

    def test_failure_collection_contract_is_preserved(self):
        self.assertIn("const failures = progressiveResults", self.source)
        self.assertIn("const successes = progressiveResults.filter(", self.source)

    def test_existing_dashboard_request_set_is_preserved(self):
        for marker in (
            '["dashboard", getWebDashboardSummary()]',
            '["dashboardEvents", getDashboardEvents()',
            '["ordersData", getOrders()]',
            '["transactionsData", getTransactions()]',
            '["portfolio", getPortfolio()]',
            '["watchlist", getWatchlist()]',
            '["watchlistFilters", getWatchlistFilters()]',
            '["decisionCenter", getDecisionCenter()]',
            '["aiAdvisor", getAIAdvisor()]',
        ):
            self.assertIn(marker, self.source)


if __name__ == "__main__":
    unittest.main()
