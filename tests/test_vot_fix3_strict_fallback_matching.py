import unittest
from datetime import date
from app.services.gpw_report_publication import _extract_recent_published_at, _watchlist_company_matches

class VOTFix3Tests(unittest.TestCase):
    def test_strict_issuer_matching(self):
        self.assertTrue(_watchlist_company_matches("VOTUM S.A.: Wyniki finansowe PSr /2026","VOT","Votum"))
        self.assertTrue(_watchlist_company_matches("Rex Concepts S.A.: Wyniki finansowe PSr /2026","REX","Rex Concepts"))
        self.assertFalse(_watchlist_company_matches("Rex Concepts S.A.: Wyniki finansowe PSr /2026","ALR","Alior Bank"))
        self.assertFalse(_watchlist_company_matches("Rex Concepts S.A.: Wyniki finansowe PSr /2026","BHW","Bank Handlowy"))
        self.assertTrue(_watchlist_company_matches("BUMECH DEFENSE PARTNERS S.A.: Wyniki finansowe PSr /2026","BMC","Bumech"))
        self.assertFalse(_watchlist_company_matches("BUMECH DEFENSE PARTNERS S.A.: Wyniki finansowe PSr /2026","APR","Auto Partner"))
    def test_first_article_timestamp_wins(self):
        html="<h1>VOTUM</h1><div>22.09.2026 17:15 publikacja</div><div>23.09.2026 17:54 inne dane</div>"
        self.assertEqual(_extract_recent_published_at(lambda u: html,"x",date(2026,9,20),date(2026,9,23)),"2026-09-22T17:15:00")
