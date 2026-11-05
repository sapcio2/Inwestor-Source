from __future__ import annotations

import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.backend.scheduled_automation import _gpw_metrics_retry_due

WARSAW = ZoneInfo("Europe/Warsaw")


class GpwReportMetricsRetryTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 5, 12, 0, tzinfo=WARSAW)

    def test_new_publication_triggers_immediately(self):
        self.assertTrue(_gpw_metrics_retry_due(
            last_attempt_at="", last_status="success", now=self.now,
            detected=1, has_recent_publications=True,
        ))

    def test_failed_attempt_is_not_retried_before_one_hour(self):
        last = (self.now - timedelta(minutes=59)).isoformat()
        self.assertFalse(_gpw_metrics_retry_due(
            last_attempt_at=last, last_status="partial", now=self.now,
            detected=0, has_recent_publications=True,
        ))

    def test_failed_attempt_is_retried_after_one_hour(self):
        last = (self.now - timedelta(hours=1)).isoformat()
        self.assertTrue(_gpw_metrics_retry_due(
            last_attempt_at=last, last_status="partial", now=self.now,
            detected=0, has_recent_publications=True,
        ))

    def test_successful_attempt_is_not_retried_without_new_publication(self):
        last = (self.now - timedelta(days=2)).isoformat()
        self.assertFalse(_gpw_metrics_retry_due(
            last_attempt_at=last, last_status="success", now=self.now,
            detected=0, has_recent_publications=True,
        ))

    def test_no_recent_publications_means_no_retry(self):
        self.assertFalse(_gpw_metrics_retry_due(
            last_attempt_at="", last_status="partial", now=self.now,
            detected=0, has_recent_publications=False,
        ))

    def test_missing_attempt_timestamp_allows_recovery_retry(self):
        self.assertTrue(_gpw_metrics_retry_due(
            last_attempt_at="", last_status="partial", now=self.now,
            detected=0, has_recent_publications=True,
        ))

    def test_malformed_attempt_timestamp_does_not_block_retry(self):
        self.assertTrue(_gpw_metrics_retry_due(
            last_attempt_at="not-a-timestamp", last_status="partial",
            now=self.now, detected=0, has_recent_publications=True,
        ))


if __name__ == "__main__":
    unittest.main()
