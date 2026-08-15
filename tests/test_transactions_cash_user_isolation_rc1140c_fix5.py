import sqlite3, unittest
from app.api.internal import InwestorAPI
from app.portfolio.cash import cash_summary
class Fix5IsolationTests(unittest.TestCase):
 def setUp(self):
  c=self.conn=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row
  c.executescript("""CREATE TABLE cash_operations(id INTEGER PRIMARY KEY,account_number TEXT,amount REAL); CREATE TABLE cash_operation_owners(cash_operation_id INTEGER,user_id INTEGER); CREATE TABLE trades(id INTEGER PRIMARY KEY,xtb_id TEXT,trade_time TEXT,side TEXT,ticker TEXT,quantity REAL,price REAL,amount REAL,fee REAL,account_number TEXT,account_type TEXT,source_file TEXT,comment TEXT); CREATE TABLE trade_owners(trade_id INTEGER,user_id INTEGER); CREATE TABLE pending_orders(id INTEGER PRIMARY KEY,account_number TEXT,reserved_amount REAL,status TEXT,side TEXT); CREATE TABLE pending_order_owners(pending_order_id INTEGER,user_id INTEGER); CREATE TABLE instruments(ticker TEXT PRIMARY KEY,ticker_full TEXT,name TEXT,market TEXT,currency TEXT);""")
  c.execute("INSERT INTO instruments VALUES('AAA','AAA.PL','AAA','GPW','PLN')"); c.execute("INSERT INTO instruments VALUES('BBB','BBB.PL','BBB','GPW','PLN')")
  c.execute("INSERT INTO cash_operations VALUES(1,'A1',1000)"); c.execute("INSERT INTO cash_operations VALUES(2,'A2',2000)"); c.execute("INSERT INTO cash_operation_owners VALUES(1,1)"); c.execute("INSERT INTO cash_operation_owners VALUES(2,2)")
  c.execute("INSERT INTO trades VALUES(1,'x1','2026-01-01','BUY','AAA',1,100,-100,0,'A1','ZWYKŁY','','')"); c.execute("INSERT INTO trades VALUES(2,'x2','2026-01-02','BUY','BBB',1,200,-200,0,'A2','ZWYKŁY','','')"); c.execute("INSERT INTO trade_owners VALUES(1,1)"); c.execute("INSERT INTO trade_owners VALUES(2,2)")
  c.execute("INSERT INTO pending_orders VALUES(1,'A1',50,'ACTIVE','BUY')"); c.execute("INSERT INTO pending_orders VALUES(2,'A2',70,'ACTIVE','BUY')"); c.execute("INSERT INTO pending_order_owners VALUES(1,1)"); c.execute("INSERT INTO pending_order_owners VALUES(2,2)"); c.commit()
 def tearDown(self): self.conn.close()
 def test_cash_user_scoped(self):
  a=cash_summary(self.conn,user_id=1); b=cash_summary(self.conn,user_id=2); self.assertEqual((a.total,a.reserved,a.available),(900,50,850)); self.assertEqual((b.total,b.reserved,b.available),(1800,70,1730)); self.assertEqual(set(a.by_account),{'A1'}); self.assertEqual(set(b.by_account),{'A2'})
 def test_cash_legacy_global(self): self.assertEqual(cash_summary(self.conn).total,2700)
 def test_transactions_user_scoped(self):
  api=InwestorAPI.__new__(InwestorAPI); api.connection=self.conn; a=api.transaction_list(user_id=1); b=api.transaction_list(user_id=2); self.assertEqual([x['ticker'] for x in a['items']],['AAA']); self.assertEqual([x['ticker'] for x in b['items']],['BBB'])
 def test_transactions_legacy_global(self):
  api=InwestorAPI.__new__(InwestorAPI); api.connection=self.conn; self.assertEqual(api.transaction_list()['total'],2)
