import unittest
from unittest.mock import Mock
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

class BackendScannerTests(unittest.TestCase):
    def setUp(self):
        self.api = Mock()
        self.api.scanner_profiles.return_value = {"profiles": [{"name":"GPW","instrument_count":20}], "periods":["1y"]}
        self.api.scanner_results.return_value = {"items": [], "total": 0, "latest_scan_time": ""}
        self.api.scanner_run.return_value = {"profile":"GPW","period":"1y","scan_time":"2026-08-05T21:00:00","duration_ms":1,"total":0,"success":0,"failed_count":0,"failed":[],"items":[]}
        self.api.close.return_value = None
        self.client = TestClient(create_app(settings=BackendSettings(auth_required=False), api_factory=lambda: self.api))
    def test_profiles_results_and_run(self):
        self.assertEqual(self.client.get('/api/v1/scanner/profiles').status_code, 200)
        self.assertEqual(self.client.get('/api/v1/scanner/results').status_code, 200)
        self.assertEqual(self.client.post('/api/v1/scanner/run', json={"profile":"GPW","period":"1y"}).status_code, 200)
    def test_openapi_documented(self):
        paths=self.client.get('/openapi.json').json()['paths']
        self.assertEqual(paths['/api/v1/scanner/run']['post']['operationId'], 'scanner.run')
        self.assertTrue(paths['/api/v1/scanner/run']['post']['description'])
