import unittest
from unittest.mock import patch
from app.backend.composite_rating_prioritization import prioritize_composite_rating_universe
class T(unittest.TestCase):
 def test_actions(self):
  ranking={"items":[{"market":"GPW","ticker":"TOP","score":80,"coverage_pct":100,"confidence_pct":80,"financial_health_score":60,"quality_score":60,"valuation_score":75},{"market":"GPW","ticker":"WATCH","score":60,"coverage_pct":100,"confidence_pct":70,"financial_health_score":50,"quality_score":50,"valuation_score":60},{"market":"GPW","ticker":"WAIT","score":48,"coverage_pct":100,"confidence_pct":70,"financial_health_score":50,"quality_score":45,"valuation_score":55},{"market":"GPW","ticker":"AVOID","score":72,"coverage_pct":40,"confidence_pct":40,"financial_health_score":60,"quality_score":60,"valuation_score":80}],"universe_count":4,"error_count":0,"errors":[]}
  with patch("app.backend.composite_rating_prioritization.rank_composite_rating_universe",return_value=ranking): r=prioritize_composite_rating_universe(object(),[])
  self.assertEqual({x["ticker"]:x["priority_action"] for x in r["items"]},{"TOP":"TOP_PICK","WATCH":"WATCH","WAIT":"WAIT","AVOID":"AVOID"})
