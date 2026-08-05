import unittest
from unittest.mock import patch
from app.backend.scanner import scanner_run
class ScannerBackendServiceTests(unittest.TestCase):
    @patch('app.backend.scanner.run_scan')
    def test_run_normalizes_response(self, run_scan):
        run_scan.return_value={"profile":"GPW","scan_time":"x","total":2,"success":1,"failed":["BAD"],"results":[]}
        result=scanner_run(object(), profile='GPW', period='1y')
        self.assertEqual(result['failed_count'],1)
        self.assertEqual(result['period'],'1y')
    def test_invalid_period(self):
        with self.assertRaises(ValueError): scanner_run(object(), profile='GPW', period='3d')
