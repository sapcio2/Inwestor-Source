from pathlib import Path
import unittest

class GPWCalendarRefreshContractRC1180bTests(unittest.TestCase):
    def test_refresh_integrates_provider_once(self):
        source = Path("app/services/events_center.py").read_text(encoding="utf-8")
        start = source.index("def refresh_all_events(")
        end = source.index("def mark_past_events(", start)
        block = source[start:end]
        self.assertEqual(block.count("sync_gpw_financial_calendar(connection, tracked)"), 1)
        self.assertIn("tracked = tracked_tickers(connection)", block)
        self.assertIn('"gpw_calendar": gpw_calendar', block)

    def test_tracked_tickers_exposes_market(self):
        source = Path("app/services/events_center.py").read_text(encoding="utf-8")
        start = source.index("def tracked_tickers(")
        end = source.index("def _existing_event(", start)
        self.assertIn('"market": str(row["market"] or "").strip().upper()', source[start:end])

if __name__ == "__main__": unittest.main()
