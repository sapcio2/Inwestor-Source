from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.backend.routes.home_assistant import (
    _ha11a_report_presentation,
    _ha11a_recent_reports,
)


class HA11aRecentReportsTests(unittest.TestCase):
    def test_report_center_rating_presentation(self):
        cases = [
            ("BARDZO DOBRY", 9.2, 5, "★★★★★", "Bardzo dobre"),
            ("DOBRY", 7.0, 4, "★★★★☆", "Dobre"),
            ("MIESZANY", 5.1, 3, "★★★☆☆", "Mieszane"),
            ("SŁABY", 3.0, 2, "★★☆☆☆", "Słabe"),
            ("BARDZO SŁABY", 1.0, 1, "★☆☆☆☆", "Bardzo słabe"),
        ]
        for rating, score, stars, stars_text, label in cases:
            with self.subTest(rating=rating):
                result = _ha11a_report_presentation({
                    "score": score, "max_score": 10.0, "rating": rating,
                    "coverage_pct": 100.0, "method": "ACTUAL_FINANCIALS",
                })
                self.assertEqual(result["rating"], rating)
                self.assertEqual(result["stars"], stars)
                self.assertEqual(result["stars_text"], stars_text)
                self.assertEqual(result["assessment"], label)
                self.assertEqual(result["method"], "ACTUAL_FINANCIALS")

    def test_no_report_assessment_does_not_invent_score(self):
        result = _ha11a_report_presentation({
            "score": None, "rating": "BRAK DANYCH", "coverage_pct": 0.0,
        })
        self.assertIsNone(result["score"])
        self.assertEqual(result["stars"], 0)
        self.assertEqual(result["stars_text"], "☆☆☆☆☆")
        self.assertEqual(result["assessment"], "Brak oceny raportu")

    def test_recent_reports_preserves_user_scope_and_report_assessment(self):
        calls = []
        def events_after_id(**kwargs):
            calls.append(kwargs)
            return [
                {"id": 20, "ticker": "SLV", "company_name": "Selvita SA",
                 "event_date": "2026-09-17", "published_at": "2026-09-17T22:44:00",
                 "title": "SELVITA", "url": "", "source": "BANKIER_ESPI"},
                {"id": 3, "ticker": "ALE", "company_name": "Allegro.eu S.A.",
                 "event_date": "2026-09-17", "published_at": "2026-09-17T00:03:00",
                 "title": "ALLEGRO", "url": "", "source": "BANKIER_ESPI"},
            ]
        api = SimpleNamespace(connection=object(), report_notification_events_after_id=events_after_id)
        assessments = {
            "SLV": {"score": 5.1, "max_score": 10.0, "rating": "MIESZANY",
                    "coverage_pct": 100.0, "strengths": ["EBIT rośnie."],
                    "weaknesses": ["FCF spada."], "method": "ACTUAL_FINANCIALS"},
            "ALE": {"score": 10.0, "max_score": 10.0, "rating": "BARDZO DOBRY",
                    "coverage_pct": 100.0, "strengths": ["Przychody rosną."],
                    "weaknesses": [], "method": "ACTUAL_FINANCIALS"},
        }
        def report_assessment(_api, *, ticker, event_date):
            self.assertEqual(event_date, "2026-09-17")
            return assessments[ticker]
        with patch("app.backend.routes.home_assistant._ha11a_report_assessment",
                   side_effect=report_assessment):
            payload = _ha11a_recent_reports(api, source_user_id=7, limit=10)
        self.assertEqual(calls, [{"user_id": 7, "after_id": 0, "limit": 500}])
        self.assertEqual(payload["assessment_source"], "REPORT_CENTER_ACTUAL_FINANCIALS")
        self.assertEqual(payload["source_user_id"], 7)
        self.assertEqual(payload["count"], 2)
        slv, ale = payload["items"]
        self.assertEqual((slv["ticker"], slv["rating"], slv["stars"]), ("SLV", "MIESZANY", 3))
        self.assertEqual((ale["ticker"], ale["rating"], ale["stars"]), ("ALE", "BARDZO DOBRY", 5))
        self.assertFalse(hasattr(api, "market_intelligence_composite_rating"))

    def test_limit_empty_is_safe(self):
        api = SimpleNamespace(connection=object(), report_notification_events_after_id=lambda **kwargs: [])
        payload = _ha11a_recent_reports(api, source_user_id=1, limit=999)
        self.assertEqual(payload["items"], [])
        self.assertEqual(payload["count"], 0)


if __name__ == "__main__":
    unittest.main()
