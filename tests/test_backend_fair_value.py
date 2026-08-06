import sqlite3, unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.backend.dependencies import get_backend_api
from app.api.internal import InwestorAPI
class BackendFairValueTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:',check_same_thread=False);self.c.row_factory=sqlite3.Row
  self.c.executescript("""CREATE TABLE fundamentals(ticker TEXT,name TEXT,market TEXT,currency TEXT,updated_at TEXT,pe REAL,pb REAL,ev_ebitda REAL,roe REAL,earnings_growth REAL,free_cash_flow REAL,market_cap REAL);CREATE TABLE quotes(ticker TEXT PRIMARY KEY,price REAL);CREATE TABLE watchlist(ticker TEXT,market TEXT,fair_value REAL,fair_value_source TEXT);INSERT INTO fundamentals VALUES('AAA','AAA','GPW','PLN','2026-08-06',10,1.2,7,18,12,100,1000);INSERT INTO quotes VALUES('AAA',20);INSERT INTO watchlist VALUES('AAA','GPW',NULL,'');""")
  app=create_app(settings=BackendSettings(auth_required=False));app.dependency_overrides[get_backend_api]=lambda:InwestorAPI(self.c);self.client=TestClient(app)
 def tearDown(self):self.c.close()
 def test_contract_and_openapi(self):
  r=self.client.post('/api/v1/fair-value/proposals/GPW/AAA');self.assertEqual(r.status_code,200,r.text);pid=r.json()['id']
  self.assertEqual(self.client.post(f'/api/v1/fair-value/proposals/{pid}/review',json={'action':'APPROVE','note':'ok'}).status_code,200)
  spec=self.client.get('/openapi.json').json();self.assertIn('/api/v1/fair-value/proposals',spec['paths'])
if __name__=='__main__':unittest.main()
