from pathlib import Path
import unittest


class FinancialCoverageAutomationWebTests(unittest.TestCase):
    def test_frontend_runs_full_automation_and_refreshes_views(self):
        text = Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn("while (batchNumber < maxBatches)", text)
        self.assertIn("skipRecentHours: 24", text)
        self.assertIn("await loadCompositeRatingRanking();", text)
        self.assertIn("await loadCompositeRatingPriorities();", text)
        self.assertIn("covered}/${eligible}", text)
        self.assertNotIn("const maxBatches = 4", text)

    def test_ui_exposes_batch_size_and_progress_region(self):
        text = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('id="composite-coverage-batch-size"', text)
        self.assertIn('id="composite-coverage-status"', text)
        self.assertIn('aria-live="polite"', text)
        self.assertIn("Automatycznie uzupełnij coverage", text)

    def test_api_sends_recent_success_cooldown(self):
        text = Path("app/frontend/api.js").read_text(encoding="utf-8")
        self.assertIn("skipRecentHours = 24", text)
        self.assertIn('params.set("skip_recent_hours", String(skipRecentHours))', text)


if __name__ == "__main__":
    unittest.main()
