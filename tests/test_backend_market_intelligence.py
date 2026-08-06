import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
class API:
 def market_intelligence_status(self): return {"provider":"TEST","target_count":1,"cached_count":1,"complete_count":1,"pending_count":0,"last_update":"2026-01-01"}
 def market_intelligence_fundamentals(self): return {"total":0,"items":[]}
 def market_intelligence_refresh_all(self): return {"updated":0,"failed_count":0,"failed":[],"total":0,"finished_at":"2026-01-01","item":None}
 def market_intelligence_refresh_one(self,**kwargs): return self.market_intelligence_refresh_all()
 def close(self): pass
class BackendMarketIntelligenceTests(unittest.TestCase):
 def setUp(self): self.client=TestClient(create_app(settings=BackendSettings(auth_required=False),api_factory=API,initialize_runtime=False))
 def test_contract(self): self.assertEqual(self.client.get('/api/v1/market-intelligence/status').status_code,200);self.assertEqual(self.client.get('/api/v1/market-intelligence/fundamentals').status_code,200);self.assertEqual(self.client.post('/api/v1/market-intelligence/fundamentals/refresh').status_code,200)
 def test_openapi(self):
  schema=self.client.get('/openapi.json').json();self.assertIn('/api/v1/market-intelligence/status',schema['paths']);self.assertIn('description',schema['paths']['/api/v1/market-intelligence/status']['get'])
