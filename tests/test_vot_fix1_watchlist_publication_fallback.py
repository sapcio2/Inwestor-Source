from __future__ import annotations

import sqlite3
import unittest
from datetime import date

from app.services.gpw_report_publication import (
    BANKIER_COMMUNICATIONS_URL,
    detect_gpw_report_publications,
    get_report_publication,
)


class VOTWatchlistPublicationFallbackTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.executescript("""
            CREATE TABLE calendar_events(
                id INTEGER PRIMARY KEY,
                ticker TEXT,
                company_name TEXT,
                event_type TEXT,
                event_date TEXT
            );
            CREATE TABLE watchlist(
                id INTEGER PRIMARY KEY,
                ticker TEXT,
                name TEXT,
                market TEXT,
                enabled INTEGER
            );
            INSERT INTO watchlist VALUES(1,'VOT','Votum','GPW',1);
        """)

    def tearDown(self):
        self.connection.close()

    @staticmethod
    def _article(day="22.09.2026", hour="17:15"):
        return f"<html><body><h1>VOTUM: Wyniki finansowe PSr /2026</h1><div>{day} {hour} publikacja</div></body></html>"

    def test_detects_vot_from_watchlist_when_past_calendar_event_is_missing(self):
        calls = []
        def fetch(url):
            calls.append(url)
            if url == BANKIER_COMMUNICATIONS_URL:
                return "<div>22.09.2026 17:15</div><a href='/votum'>VOTUM: Wyniki finansowe PSr /2026</a>"
            if url.endswith('/votum'):
                return self._article()
            raise AssertionError(url)

        result = detect_gpw_report_publications(
            self.connection, fetch=fetch, today=date(2026, 9, 23), lookback_days=3
        )
        self.assertEqual(result["detected"], 1)
        publication = get_report_publication(
            self.connection, ticker="VOT", event_date="2026-09-22"
        )
        self.assertIsNotNone(publication)
        self.assertEqual(publication["published_at"], "2026-09-22T17:15:00")
        self.assertIn("VOTUM", publication["title"].upper())

    def test_does_not_assign_foreign_company_report_to_vot(self):
        def fetch(url):
            if url == BANKIER_COMMUNICATIONS_URL:
                return "<div>22.09.2026 17:15</div><a href='/pzu'>PZU: Wyniki finansowe PSr /2026</a>"
            raise AssertionError(f"foreign article should not be fetched: {url}")

        result = detect_gpw_report_publications(
            self.connection, fetch=fetch, today=date(2026, 9, 23), lookback_days=3
        )
        self.assertEqual(result["detected"], 0)
        self.assertIsNone(get_report_publication(
            self.connection, ticker="VOT", event_date="2026-09-22"
        ))

    def test_disabled_watchlist_company_is_not_a_fallback_candidate(self):
        self.connection.execute("UPDATE watchlist SET enabled=0 WHERE ticker='VOT'")
        self.connection.commit()
        result = detect_gpw_report_publications(
            self.connection,
            fetch=lambda url: (_ for _ in ()).throw(AssertionError(url)),
            today=date(2026, 9, 23),
            lookback_days=3,
        )
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["candidates"], 0)

    def test_legacy_database_without_watchlist_keeps_calendar_behavior(self):
        self.connection.execute(
            "INSERT INTO calendar_events VALUES(1,'TPE','Tauron','RAPORT','2026-09-23')"
        )
        self.connection.execute("DROP TABLE watchlist")
        self.connection.commit()
        def fetch(url):
            if url == BANKIER_COMMUNICATIONS_URL:
                return "<div>23.09.2026 08:00</div><a href='/tpe'>TAURONPE: Wyniki finansowe PSr /2026</a>"
            if url.endswith('/tpe'):
                return "<div>23.09.2026 08:00</div>"
            raise AssertionError(url)
        result = detect_gpw_report_publications(
            self.connection, fetch=fetch, today=date(2026, 9, 23)
        )
        self.assertEqual(result["detected"], 1)


if __name__ == "__main__":
    unittest.main()
