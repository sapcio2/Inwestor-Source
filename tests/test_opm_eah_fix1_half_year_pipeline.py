from __future__ import annotations
import sqlite3, unittest
from app.services.gpw_report_publication import _extract_links
from app.services.gpw_report_metrics import extract_bankier_half_year_metrics
from app.services.report_center import _gpw_official_statement_from_overrides

class OpmEahFix1Tests(unittest.TestCase):
    def test_strict_p_form_is_report_but_loose_p_is_not(self):
        html='<a href="/opm">OPTEAM S.A.: P /2026: formularz raportu półrocznego</a>'
        self.assertEqual(len(_extract_links(html)),1)
        self.assertEqual(_extract_links('<a href="/x">XYZ: P /2026 inne zdarzenie</a>'),[])

    def test_h1_parser_keeps_current_and_prior_separate(self):
        html = """
        <table>
        <tr><th>WYBRANE DANE FINANSOWE w tys. PLN</th><th>01.01.2026-30.06.2026</th><th>01.01.2025-30.06.2025</th></tr>
        <tr><td>Przychody ze sprzedaży</td><td>46 261</td><td>39 099</td></tr>
        <tr><td>Zysk (strata) z działalności operacyjnej</td><td>816</td><td>-5 253</td></tr>
        <tr><td>Zysk (strata) netto</td><td>347</td><td>-4 574</td></tr>
        <tr><td>Zysk na jedną akcję</td><td>0,04</td><td>-0,58</td></tr>
        </table>"""
        got=extract_bankier_half_year_metrics(html,period_end="2026-06-30")
        self.assertEqual(got["2026-06-30"]["revenue"],46261000.0)
        self.assertEqual(got["2025-06-30"]["revenue"],39099000.0)
        self.assertEqual(got["2026-06-30"]["eps"],0.04)

    def test_report_center_scores_only_with_comparable_h1(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        c.execute("CREATE TABLE report_publications(id INTEGER PRIMARY KEY,ticker TEXT,event_date TEXT,title TEXT)")
        c.execute("CREATE TABLE report_metric_overrides(id INTEGER PRIMARY KEY,ticker TEXT,event_date TEXT,period_end TEXT,metric TEXT,value REAL,currency TEXT,source TEXT,source_published_at TEXT)")
        c.execute("INSERT INTO report_publications VALUES(1,'OPM','2026-09-24','OPTEAM S.A.: P /2026: formularz raportu półrocznego')")
        rows=[("2026-06-30","revenue",46261000.0),("2026-06-30","ebit",816000.0),("2026-06-30","net_income",347000.0),("2025-06-30","revenue",39099000.0),("2025-06-30","ebit",-5253000.0),("2025-06-30","net_income",-4574000.0)]
        for i,(period,metric,value) in enumerate(rows,1):
            c.execute("INSERT INTO report_metric_overrides VALUES(?,?,?,?,?,?,?,?,?)",(i,"OPM","2026-09-24",period,metric,value,"PLN","OFFICIAL_REPORT","2026-09-24T19:46:00"))
        result=_gpw_official_statement_from_overrides(c,ticker="OPM",event_date="2026-09-24")
        self.assertEqual(result["period_type"],"HALF_YEAR")
        self.assertTrue(result["half_year_comparable"])
        self.assertEqual(result["comparison"]["yoy_period_end"],"2025-06-30")
        self.assertIsNone(result["comparison"]["metrics"]["revenue"]["qoq_pct"])
        self.assertIsNotNone(result["comparison"]["metrics"]["revenue"]["yoy_pct"])
        self.assertNotIn("assessment_blocked_reason",result)
        self.assertIsNotNone(result["assessment"]["score"])
        c.close()

if __name__=="__main__": unittest.main()
