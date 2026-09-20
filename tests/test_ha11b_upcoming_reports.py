import sqlite3
import unittest
from unittest.mock import patch
from app.backend.routes.home_assistant import _ha11b_upcoming_reports

class FakeAPI:
    def __init__(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
    def watchlist_items(self, *, user_id, enabled_only=True):
        self.watchlist_call = (user_id, enabled_only)
        return [{"ticker":"OPM","enabled":True}]

class HA11bUpcomingReportsTests(unittest.TestCase):

    def test_endpoint_resolves_reader_to_source_user(self):
        from pathlib import Path
        source = Path("app/backend/routes/home_assistant.py").read_text(encoding="utf-8")
        self.assertIn('reader_user_id = int(identity.user["id"])', source)
        self.assertIn(
            "source_user_id = api.home_assistant_source_user_id(reader_user_id)",
            source,
        )
        self.assertIn("if source_user_id is None:", source)
        self.assertIn("user_id=int(source_user_id)", source)
        self.assertNotIn(
            'api, user_id=int(identity.user["id"]), days=days',
            source,
        )

    @patch("app.services.report_center.build_report_center")
    def test_user_scope_horizon_and_projection(self, build):
        from datetime import date, timedelta
        today=date.today()
        d2=(today+timedelta(days=2)).isoformat()
        d6=(today+timedelta(days=6)).isoformat()
        d8=(today+timedelta(days=8)).isoformat()
        build.return_value={"items":[
            {"ticker":"OPM","company_name":"OPTeam SA","event_date":d2,"status":"PLANOWANE","source":"STREFA_INWESTOROW","in_portfolio":False,"in_watchlist":True,"mine":True,"has_publication":False},
            {"ticker":"EAH","company_name":"Esotiq&Henderson SA","event_date":d6,"status":"PLANOWANE","source":"STREFA_INWESTOROW","in_portfolio":True,"in_watchlist":False,"mine":True,"has_publication":False},
            {"ticker":"LATE","company_name":"Late","event_date":d8,"status":"PLANOWANE","source":"X","mine":True,"has_publication":False},
            {"ticker":"PUB","company_name":"Published","event_date":d2,"status":"RAPORT OPUBLIKOWANY","source":"X","mine":True,"has_publication":True},
            {"ticker":"MISS","company_name":"Missing","event_date":"","missing_date":True},
        ]}
        api=FakeAPI()
        result=_ha11b_upcoming_reports(api,user_id=7,days=7)
        self.assertEqual(api.watchlist_call,(7,True))
        self.assertEqual(build.call_args.kwargs["user_id"],7)
        self.assertEqual(build.call_args.kwargs["watchlist_tickers"],{"OPM"})
        self.assertEqual(result["foundation"],"HA11b")
        self.assertTrue(result["read_only"])
        self.assertEqual(result["source_user_id"],7)
        self.assertEqual(result["horizon_days"],7)
        self.assertEqual(result["count"],2)
        self.assertEqual([x["ticker"] for x in result["items"]],["OPM","EAH"])
        self.assertEqual(result["items"][0]["days_until"],2)
        self.assertEqual(result["items"][0]["source"],"STREFA_INWESTOROW")

    @patch("app.services.report_center.build_report_center")
    def test_horizon_is_clamped(self, build):
        build.return_value={"items":[]}
        api=FakeAPI()
        self.assertEqual(_ha11b_upcoming_reports(api,user_id=1,days=0)["horizon_days"],7)
        self.assertEqual(_ha11b_upcoming_reports(api,user_id=1,days=999)["horizon_days"],90)

if __name__=="__main__":
    unittest.main()
