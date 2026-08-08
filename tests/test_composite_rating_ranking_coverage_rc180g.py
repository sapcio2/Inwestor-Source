import unittest
from unittest.mock import patch
from app.backend.composite_rating_ranking import rank_composite_rating_universe
class T(unittest.TestCase):
 def test_filter(self):
  def f(c,*,market,ticker): return {"score":50,"rating":"HOLD","coverage_pct":100 if ticker=="F" else 70,"confidence_pct":70,"available_components":4,"total_components":4,"components":[]}
  with patch("app.backend.composite_rating_ranking.composite_rating_service",side_effect=f): r=rank_composite_rating_universe(object(),[{"market":"GPW","ticker":"F"},{"market":"GPW","ticker":"P"}],min_coverage_pct=75)
  self.assertEqual([x["ticker"] for x in r["items"]],["F"])
