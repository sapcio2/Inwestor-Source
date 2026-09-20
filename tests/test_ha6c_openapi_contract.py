from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

class HA6cOpenAPIContractTests(unittest.TestCase):
    def test_namespace_includes_positions_and_only_get_endpoints(self):
        app=create_app(settings=BackendSettings(auth_required=True),initialize_runtime=False)
        with TestClient(app) as c: spec=c.get('/openapi.json').json()
        paths={p for p in spec['paths'] if p.startswith('/api/v1/home-assistant/')}
        self.assertEqual(paths,{
          '/api/v1/home-assistant/status','/api/v1/home-assistant/portfolio',
          '/api/v1/home-assistant/sensors','/api/v1/home-assistant/health',
          '/api/v1/home-assistant/freshness',
      '/api/v1/home-assistant/positions',
      '/api/v1/home-assistant/history/{ticker}',
    '/api/v1/home-assistant/watchlist',
      '/api/v1/home-assistant/report-notifications',
                '/api/v1/home-assistant/recent-reports',
                '/api/v1/home-assistant/upcoming-reports',
                '/api/v1/home-assistant/dividend-calendar',
                '/api/v1/home-assistant/dividend-events',
      '/api/v1/home-assistant/entities',
      '/api/v1/home-assistant/buy-signals',
            '/api/v1/home-assistant/buy-signal-events',
            '/api/v1/home-assistant/report-events',
            '/api/v1/home-assistant/system-alerts',
                '/api/v1/home-assistant/system-alert-events',})
        for p in paths: self.assertEqual(set(spec['paths'][p]),{'get'})
        self.assertEqual(spec['paths']['/api/v1/home-assistant/freshness']['get']['operationId'],
                         'home_assistant.freshness')

if __name__=='__main__': unittest.main()
