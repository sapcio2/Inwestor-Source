import unittest
from app.backend.schemas import CompositeRatingPriorityResponse
class T(unittest.TestCase):
 def test_schema(self):
  x=CompositeRatingPriorityResponse.model_validate({"items":[],"count":0,"universe_count":0,"error_count":0,"errors":[],"min_coverage_pct":75,"limit":50,"counts":{"TOP_PICK":0,"WATCH":0,"WAIT":0,"AVOID":0}}); self.assertEqual(x.count,0)
