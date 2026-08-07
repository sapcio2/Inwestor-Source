import unittest
from app.backend.beneish import _risk_class


class BeneishMScoreRiskRC170h4bTests(unittest.TestCase):
    def test_risk_bands(self):
        self.assertEqual(_risk_class(-1.77), "HIGH")
        self.assertEqual(_risk_class(-1.78), "WATCH")
        self.assertEqual(_risk_class(-2.00), "WATCH")
        self.assertEqual(_risk_class(-2.22), "LOW")
        self.assertEqual(_risk_class(-3.00), "LOW")
        self.assertEqual(_risk_class(None), "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
