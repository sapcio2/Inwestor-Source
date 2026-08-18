from pathlib import Path
import unittest


class HistoricalPriceFullUpdateContractRC1170eTests(unittest.TestCase):
    def test_canonical_full_update_keeps_benchmarks_and_adds_instrument_history(self):
        source = Path("app/services/automation.py").read_text(encoding="utf-8")
        self.assertIn('result["benchmark_update"] = benchmark_update', source)
        self.assertIn(
            'result["historical_price_update"] = historical_price_update',
            source,
        )
        self.assertIn("update_instrument_histories_incremental", source)

    def test_history_enrichment_failure_does_not_rewrite_canonical_full_status(self):
        source = Path("app/services/automation.py").read_text(encoding="utf-8")
        marker = "# RC1.17.0e — public instrument history"
        self.assertIn(marker, source)
        tail = source[source.index(marker):]
        self.assertNotIn('result["status"] = "FAILED"', tail)
        self.assertIn('"status": "partial"', tail)

    def test_auto_sync_does_not_run_from_dashboard_or_scenario_click(self):
        for path in (
            "app/frontend/app.js",
            "app/frontend/portfolio_simulator.js",
            "app/backend/routes/portfolio.py",
        ):
            source = Path(path).read_text(encoding="utf-8")
            self.assertNotIn("update_instrument_histories_incremental", source)


if __name__ == "__main__":
    unittest.main()
