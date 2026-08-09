import sqlite3
import unittest
from app.api.internal import _rc181f_aggregate_portfolio_position

class FakeAPI:
    def __init__(self, connection):
        self.connection = connection

class T(unittest.TestCase):
    def setUp(self):
        self.conn=sqlite3.connect(":memory:")
        self.conn.row_factory=sqlite3.Row
        self.conn.executescript("""
        CREATE TABLE instruments(ticker TEXT PRIMARY KEY,ticker_full TEXT,name TEXT,market TEXT,currency TEXT);
        CREATE TABLE trades(id INTEGER PRIMARY KEY,xtb_id TEXT,trade_time TEXT,side TEXT,ticker TEXT,quantity REAL,price REAL,amount REAL,fee REAL,account_number TEXT,account_type TEXT,source_file TEXT,comment TEXT);
        CREATE TABLE quotes(ticker TEXT PRIMARY KEY,price REAL,quote_time TEXT);
        CREATE TABLE fx_rates(pair TEXT PRIMARY KEY,rate REAL);
        CREATE TABLE fundamentals(ticker TEXT,market TEXT,sector TEXT);
        CREATE TABLE company_metadata(ticker TEXT PRIMARY KEY,sector TEXT,liquidity_risk TEXT);
        """)
        self.conn.execute("INSERT INTO instruments VALUES('OPM','OPM.PL','OPTeam','GPW','PLN')")
        self.conn.execute("INSERT INTO instruments VALUES('ATG','ATG.PL','ATM','GPW','PLN')")
        self.conn.execute("INSERT INTO quotes VALUES('OPM',6.15,'now')")
        self.conn.execute("INSERT INTO quotes VALUES('ATG',3.66,'now')")
        self.conn.execute("INSERT INTO fx_rates VALUES('USDPLN',4.0)")
        self.conn.execute("INSERT INTO fx_rates VALUES('EURPLN',4.3)")
    def add(self,id_,ticker,qty,price,acc,typ):
        self.conn.execute("INSERT INTO trades VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (id_,str(id_),"2026-01-01","BUY",ticker,qty,price,-qty*price,0,acc,typ,"x.csv",""))
    def test_opm_two_accounts(self):
        self.add(1,"OPM",1300,6.02,"54695441","ZWYKŁY")
        self.add(2,"OPM",500,5.91,"55103617","IKE")
        r=_rc181f_aggregate_portfolio_position(FakeAPI(self.conn),"GPW","OPM")
        self.assertEqual(r["shares"],1800.0)
        self.assertEqual(r["account_count"],2)
        self.assertEqual(r["account_types"],["IKE","ZWYKŁY"])
    def test_atg_ike_only(self):
        self.add(1,"ATG",2200,3.95,"55103617","IKE")
        r=_rc181f_aggregate_portfolio_position(FakeAPI(self.conn),"GPW","ATG")
        self.assertEqual(r["shares"],2200.0)
        self.assertEqual(r["account_types"],["IKE"])
