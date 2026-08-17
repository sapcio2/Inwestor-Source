from pathlib import Path
import unittest


class DashboardCoreReadyLoadingRC1170cFix4Tests(unittest.TestCase):
    def setUp(self):
        self.source = Path("app/frontend/app.js").read_text(encoding="utf-8")

    def test_refresh_in_flight_guard_is_separate_from_button_loading_state(self):
        self.assertIn("refreshInFlight: false,", self.source)
        self.assertIn("if (state.refreshInFlight) return;", self.source)
        self.assertIn("state.refreshInFlight = true;", self.source)
        self.assertIn("state.refreshInFlight = false;", self.source)

    def test_core_request_set_contains_fast_operational_data(self):
        self.assertIn("const coreRequestNames = new Set([", self.source)
        for marker in (
            '"ordersData"',
            '"transactionsData"',
            '"portfolio"',
        ):
            self.assertIn(marker, self.source)

    def test_slow_dashboard_is_not_in_core_request_set(self):
        start = self.source.index("const coreRequestNames = new Set([")
        end = self.source.index("]);", start)
        core_block = self.source[start:end]
        for slow_name in (
            '"dashboard"',
            '"dashboardEvents"',
            '"decisionCenter"',
            '"aiAdvisor"',
            '"watchlist"',
            '"watchlistFilters"',
        ):
            self.assertNotIn(slow_name, core_block)

    def test_button_loading_is_released_when_core_is_complete(self):
        self.assertIn(
            "completedCore.size === coreRequestNames.size && state.loading",
            self.source,
        )
        self.assertIn("state.loading = false;", self.source)

    def test_full_refresh_still_waits_for_all_requests_before_final_cleanup(self):
        self.assertIn(
            "const progressiveResults = await Promise.all(settledPromises);",
            self.source,
        )
        self.assertIn("state.refreshInFlight = false;", self.source)


if __name__ == "__main__":
    unittest.main()
