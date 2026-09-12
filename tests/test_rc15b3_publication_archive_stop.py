from __future__ import annotations

import sqlite3
import unittest
from datetime import date

from app.services.gpw_report_publication import (
    BANKIER_COMMUNICATIONS_URL,
    _extract_feed_dates,
    detect_gpw_report_publications,
)


class RC15b3PublicationArchiveStopTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.execute(
            "CREATE TABLE calendar_events (ticker TEXT, company_name TEXT, event_date TEXT, event_type TEXT)"
        )

    def tearDown(self):
        self.connection.close()

    def _insert_event(self, event_date="2026-09-10"):
        self.connection.execute(
            "INSERT INTO calendar_events VALUES ('XYZ','XYZ',?,'RAPORT')",
            (event_date,),
        )
        self.connection.commit()

    def test_extract_feed_dates_supports_both_formats(self):
        html = "<div>12.09.2026 17:21</div><div>2026-09-11 08:05</div>"
        self.assertEqual(
            _extract_feed_dates(html),
            [date(2026, 9, 11), date(2026, 9, 12)],
        )

    def test_unresolved_candidate_stops_when_archive_is_older(self):
        self._insert_event()
        calls = []

        def fetch(url):
            calls.append(url)
            if url == BANKIER_COMMUNICATIONS_URL:
                return "<div>10.09.2026 18:00</div><a href='/x'>OTHER: Wyniki finansowe QSr /2026</a>"
            if url == f"{BANKIER_COMMUNICATIONS_URL}/2":
                return "<div>09.09.2026 18:00</div><a href='/y'>OTHER2: Wyniki finansowe QSr /2026</a>"
            raise AssertionError(url)

        result = detect_gpw_report_publications(
            self.connection, fetch=fetch, today=date(2026, 9, 12), lookback_days=3
        )
        self.assertEqual(result["pages_scanned"], 2)
        self.assertEqual(result["unresolved"], 1)
        self.assertEqual(len(calls), 2)

    def test_missing_dates_preserves_conservative_behavior(self):
        self._insert_event()
        calls = []

        def fetch(url):
            calls.append(url)
            if url == BANKIER_COMMUNICATIONS_URL:
                return "<a href='/x'>OTHER: Wyniki finansowe QSr /2026</a>"
            if url == f"{BANKIER_COMMUNICATIONS_URL}/2":
                return "<div>09.09.2026 18:00</div><a href='/y'>OTHER2: Wyniki finansowe QSr /2026</a>"
            raise AssertionError(url)

        result = detect_gpw_report_publications(
            self.connection, fetch=fetch, today=date(2026, 9, 12), lookback_days=3
        )
        self.assertEqual(result["pages_scanned"], 2)
        self.assertEqual(len(calls), 2)

    def test_newer_archive_date_does_not_stop_too_early(self):
        self._insert_event()
        calls = []

        def fetch(url):
            calls.append(url)
            if url == BANKIER_COMMUNICATIONS_URL:
                return "<div>11.09.2026 18:00</div><a href='/x'>OTHER: Wyniki finansowe QSr /2026</a>"
            if url == f"{BANKIER_COMMUNICATIONS_URL}/2":
                return "<div>09.09.2026 18:00</div><a href='/y'>OTHER2: Wyniki finansowe QSr /2026</a>"
            raise AssertionError(url)

        result = detect_gpw_report_publications(
            self.connection, fetch=fetch, today=date(2026, 9, 12), lookback_days=3
        )
        self.assertEqual(result["pages_scanned"], 2)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
