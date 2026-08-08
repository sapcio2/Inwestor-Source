import unittest
from app.backend.schemas import CompositeRatingRankingResponse
class T(unittest.TestCase):
 def test_schema(self):
  x=CompositeRatingRankingResponse.model_validate({"items":[],"count":0,"universe_count":0,"error_count":0,"errors":[],"min_coverage_pct":75,"limit":50}); self.assertEqual(x.limit,50)
