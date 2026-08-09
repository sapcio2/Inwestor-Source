
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")


class DailyActionSourceFeedWiringRC1100GTests(unittest.TestCase):
    def test_shared_source_event_contract_exists(self):
        self.assertIn("inwestor:daily-action-source-records", DETAILS)
        self.assertIn("function handleDailyActionSourceRecordsEvent(event)", DETAILS)

    def test_event_handler_registers_source_records(self):
        self.assertIn("registerDailyActionSourceRecords(source, records)", DETAILS)

    def test_three_source_scopes_exist(self):
        for token in ("watchlist:", "portfolio:", "scanner:"):
            self.assertIn(token, APP)

    def test_dom_collector_exists(self):
        self.assertIn("function collectDailyActionSourceRecordsFromDom(root)", APP)
        self.assertIn("[data-symbol], [data-ticker], [data-instrument]", APP)

    def test_feed_emitter_exists(self):
        self.assertIn("function emitDailyActionSourceRecords(source, records)", APP)
        self.assertIn('new CustomEvent(', APP)
        self.assertIn('"inwestor:daily-action-source-records"', APP)

    def test_feed_refresh_and_observer_exist(self):
        self.assertIn("function refreshDailyActionSourceFeeds()", APP)
        self.assertIn("function scheduleDailyActionSourceFeedRefresh()", APP)
        self.assertIn("const dailyActionSourceFeedObserver = new MutationObserver", APP)

    def test_records_are_normalized_to_symbol_name_history(self):
        self.assertIn("records.push({ symbol, name, history: [] });", APP)


if __name__ == "__main__":
    unittest.main()
