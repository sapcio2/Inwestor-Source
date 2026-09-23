import sqlite3, unittest
from app.services.report_center import _official_report_period_type
class VOTFix5Tests(unittest.TestCase):
    def test_psr_and_qsr_and_legacy(self):
        c=sqlite3.connect(":memory:")
        c.execute("CREATE TABLE report_publications(id INTEGER PRIMARY KEY,ticker TEXT,event_date TEXT,title TEXT)")
        c.execute("INSERT INTO report_publications VALUES(1,'VOT','2026-09-22','VOTUM S.A.: Wyniki finansowe PSr /2026')")
        self.assertEqual(_official_report_period_type(c,ticker="VOT",event_date="2026-09-22"),"HALF_YEAR")
        c.execute("UPDATE report_publications SET title='VOTUM S.A.: Wyniki finansowe QSr /2026'")
        self.assertEqual(_official_report_period_type(c,ticker="VOT",event_date="2026-09-22"),"QUARTERLY")
        c.close()
        d=sqlite3.connect(":memory:")
        self.assertEqual(_official_report_period_type(d,ticker="VOT",event_date="2026-09-22"),"QUARTERLY")
        d.close()
if __name__=="__main__": unittest.main()
