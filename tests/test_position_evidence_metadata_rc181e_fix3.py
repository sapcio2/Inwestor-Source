from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_metadata(self):
        t=Path("app/api/internal.py").read_text()
        self.assertIn('"position_detection_status":', t)
        self.assertIn('"OWNED_WEIGHT_UNKNOWN"', t)
        self.assertIn('"position_weight_available":', t)
