from __future__ import annotations
import unittest
from unittest.mock import patch

from app.backend.routes.home_assistant import _ha11a_recent_reports


class FakeAPI:
    def __init__(self, events):
        self.events = events
        self.calls = []

    def report_notification_events_after_id(self, *, user_id, after_id=0, limit=500):
        self.calls.append((user_id, after_id, limit))
        return self.events


def item(event_id, date, ticker='CMP', published_at=None):
    return {
        'id': event_id, 'ticker': ticker, 'company_name': ticker,
        'event_date': date,
        'published_at': date + 'T12:00:00' if published_at is None else published_at,
        'title': 'Raport ' + ticker, 'url': '', 'source': 'BANKIER_ESPI',
    }


class HA11aReportSortFix1Tests(unittest.TestCase):
    def get_items(self, events, limit=10):
        api = FakeAPI(events)
        with patch('app.backend.routes.home_assistant._ha11a_report_assessment', return_value={}), \
             patch('app.backend.routes.home_assistant._ha11a_report_presentation', return_value={}):
            result = _ha11a_recent_reports(api, source_user_id=1, limit=limit)
        self.assertEqual(api.calls, [(1, 0, 500)])
        return result['items']

    def test_late_backfill_does_not_displace_newer_publication(self):
        events = [item(101, '2026-10-07'), item(200, '2026-09-28'), item(150, '2026-10-02')]
        self.assertEqual([x['id'] for x in self.get_items(events, limit=2)], [101, 150])

    def test_same_publication_date_tiebreaks_by_id(self):
        events = [item(4, '2026-10-02'), item(9, '2026-10-02')]
        self.assertEqual([x['id'] for x in self.get_items(events)], [9, 4])

    def test_missing_published_at_falls_back_to_event_date(self):
        events = [item(50, '2026-10-01', published_at=''), item(12, '2026-10-03')]
        self.assertEqual([x['id'] for x in self.get_items(events)], [12, 50])


if __name__ == '__main__':
    unittest.main()
