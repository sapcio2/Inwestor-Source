import sqlite3
import unittest
from unittest.mock import patch

from app.services.report_center import build_report_center


class VotFix6PublicationOnlyReportCenterTests(unittest.TestCase):
    def db(self):
        con = sqlite3.connect(':memory:')
        con.row_factory = sqlite3.Row
        con.executescript('''
            CREATE TABLE trades(id INTEGER PRIMARY KEY,ticker TEXT,side TEXT,quantity REAL);
            CREATE TABLE trade_owners(trade_id INTEGER,user_id INTEGER);
            CREATE TABLE calendar_events(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,event_date TEXT,status TEXT,source TEXT,notes TEXT);
            CREATE TABLE calendar_event_owners(calendar_event_id INTEGER,user_id INTEGER);
            CREATE TABLE report_publications(id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_date TEXT,published_at TEXT,title TEXT,url TEXT,source TEXT);
            INSERT INTO trades VALUES(1,'VOT','BUY',10);
            INSERT INTO trade_owners VALUES(1,1);
            INSERT INTO report_publications VALUES(65,'VOT','VOTUM S.A.','2026-09-22','2026-09-22T17:15:00','VOTUM S.A.: Wyniki finansowe PSr /2026','https://example.test/vot','BANKIER_ESPI');
        ''')
        return con

    def test_publication_only_owned_report_is_visible(self):
        con = self.db()
        with patch('app.services.report_center.date') as mocked_date, patch(
            'app.services.report_center._gpw_official_statement_from_overrides', return_value={'period_type':'HALF_YEAR'}
        ):
            mocked_date.today.return_value.isoformat.return_value = '2026-09-23'
            result = build_report_center(con, user_id=1)
        rows = [x for x in result['items'] if x['ticker']=='VOT' and x['event_date']=='2026-09-22']
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['has_publication'])
        self.assertTrue(rows[0]['has_financial_statement'])
        self.assertEqual(rows[0]['status'], 'OCENIONE')
        self.assertEqual(rows[0]['id'], 'publication:65')
        self.assertFalse(any(x.get('id') == 'missing-report:VOT' for x in result['items']))

    def test_calendar_row_prevents_publication_duplicate(self):
        con = self.db()
        con.execute("INSERT INTO calendar_events VALUES(7,'VOT','VOTUM S.A.','RAPORT','2026-09-22','PLANOWANE','TEST','')")
        con.execute('INSERT INTO calendar_event_owners VALUES(7,1)')
        # Existing calendar path needs a minimal canonical table.
        con.execute('''CREATE TABLE financial_statements(id INTEGER PRIMARY KEY,market TEXT,ticker TEXT,period_end TEXT,period_type TEXT,fiscal_year INTEGER,fiscal_quarter INTEGER,currency TEXT,revenue REAL,ebitda REAL,ebit REAL,net_income REAL,eps REAL,operating_cash_flow REAL,free_cash_flow REAL,source TEXT,reported_at TEXT)''')
        with patch('app.services.report_center.date') as mocked_date, patch(
            'app.services.report_center._financial_statement_summary', return_value=None
        ), patch(
            'app.services.report_center._gpw_official_statement_from_overrides', return_value={'period_type':'HALF_YEAR'}
        ), patch(
            'app.services.gpw_report_publication.get_report_publication', return_value={'source':'BANKIER_ESPI','url':'https://example.test/vot','published_at':'2026-09-22T17:15:00'}
        ):
            mocked_date.today.return_value.isoformat.return_value = '2026-09-23'
            result = build_report_center(con, user_id=1)
        rows = [x for x in result['items'] if x['ticker']=='VOT' and x['event_date']=='2026-09-22']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], 7)

    def test_other_users_publication_is_not_exposed(self):
        con = self.db()
        con.execute("INSERT INTO report_publications VALUES(66,'ABC','ABC S.A.','2026-09-22','2026-09-22T18:00:00','ABC: Wyniki finansowe','https://example.test/abc','BANKIER_ESPI')")
        with patch('app.services.report_center.date') as mocked_date:
            mocked_date.today.return_value.isoformat.return_value = '2026-09-23'
            result = build_report_center(con, user_id=1)
        self.assertFalse(any(x['ticker']=='ABC' for x in result['items']))


if __name__ == '__main__':
    unittest.main()
